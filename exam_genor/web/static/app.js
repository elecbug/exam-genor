import { el, btn, field, fields, panel, icons, icon, saveFile } from "./ui.js";
import { tabs, drawForm, outputFields, docNames } from "./forms.js";

const $ = (id) => document.getElementById(id);
let project,
  defaults,
  sample,
  tab = "metadata",
  raw = false,
  rawChanged = false,
  index = 0;
let account = null,
  projectId = null,
  revision = null,
  dirty = false,
  editVersion = 0,
  workspaceVersion = 0,
  saveBusy = false;
let pages = [],
  page = 0,
  previewZoom = 100,
  previewVersion = 0,
  previewTimer,
  noticeTimer,
  requestController;
const modal = $("modal");
const minZoom = 50,
  maxZoom = 250,
  zoomStep = 25;
const parts = {
  project: ["전체 프로젝트", "project.json"],
  metadata: ["시험 정보", "meta.json"],
  questions: ["문제은행", "questions.jsonl"],
  style: ["스타일", "style.json"],
  blueprint: ["출제 조건", "blueprint.json"],
  settings: ["출력 설정", "settings.json"],
};
function note(message) {
  $("notice").textContent = message;
  $("notice").hidden = false;
  clearTimeout(noticeTimer);
  noticeTimer = setTimeout(() => ($("notice").hidden = true), 3800);
}
function showDialog(title, ...nodes) {
  $("modal-title").textContent = title;
  $("modal-error").hidden = true;
  $("modal-body").replaceChildren(el("div", { class: "stack" }, ...nodes));
  icons(modal);
  if (!modal.open) modal.showModal();
}
function fail(error) {
  const message = error.message || String(error);
  if (modal.open) {
    $("modal-error").textContent = message;
    $("modal-error").hidden = false;
  } else note(message);
}
function action(fn) {
  return async (...args) => {
    try {
      await fn(...args);
    } catch (e) {
      fail(e);
    }
  };
}
async function api(path, method = "GET", data, signal) {
  const options = { method, credentials: "same-origin", signal };
  if (method !== "GET") {
    options.headers = {
      "Content-Type": "application/json",
      "X-Exam-Editor": "1",
    };
    options.body = JSON.stringify(data ?? {});
  }
  const response = await fetch("/api/" + path, options);
  if (!response.ok) {
    let info = {};
    try {
      info = await response.json();
    } catch {}
    const error = Error(
      info.error || "요청을 완료하지 못했습니다 (" + response.status + ").",
    );
    error.status = response.status;
    if (
      response.status === 401 &&
      (path.startsWith("projects") || path.startsWith("style-templates"))
    ) {
      account = null;
      if (project) updateHeader();
    }
    throw error;
  }
  return response;
}
function shape(p) {
  if (
    !p ||
    p.version !== 1 ||
    !Array.isArray(p.questions) ||
    !p.questions.every((q) => q && typeof q === "object" && !Array.isArray(q))
  )
    throw Error("프로젝트 형식 또는 문제은행 배열을 확인하세요.");
  for (const k of ["metadata", "style", "settings", "blueprint", "figures"])
    if (!p[k] || typeof p[k] !== "object" || Array.isArray(p[k]))
      throw Error(k + " 항목은 객체여야 합니다.");
  if (p.metadata.title != null && typeof p.metadata.title !== "string")
    throw Error("시험지 제목은 문자열이어야 합니다.");
  return p;
}
function baseName() {
  return (
    (project.metadata.title || "시험지")
      .replace(/[<>:"/\\|?*\u0000-\u001f]/g, "_")
      .trim()
      .slice(0, 80) || "시험지"
  );
}
function updateHeader() {
  $("project-title").textContent =
    project.metadata.title?.trim() || "제목 없는 시험지";
  $("save-state").textContent = dirty
    ? "변경됨"
    : projectId
      ? "저장됨"
      : "새 프로젝트";
  $("account").querySelector("span").textContent = account || "로그인";
  const q = document.querySelector('[data-count="questions"]'),
    f = document.querySelector('[data-count="figures"]');
  if (q) q.textContent = project.questions.length;
  if (f) f.textContent = Object.keys(project.figures).length;
}
function touch() {
  dirty = true;
  editVersion++;
  updateHeader();
  schedulePreview();
}
function ctx() {
  return {
    p: project,
    defaults,
    index,
    choose: (i) => (index = i),
    redraw: draw,
    touch,
    note,
    verify: action(verify),
  };
}
function buildNav() {
  $("nav").replaceChildren(
    ...tabs.map(([key, title, symbol]) => {
      const b = el(
        "button",
        {
          class:
            (tab === key ? "active " : "") + (key === "style" ? "split" : ""),
          onclick: () => {
            if (commitRaw()) {
              tab = key;
              buildNav();
              draw();
            }
          },
        },
        icon(symbol),
        title,
        ...(["questions", "figures"].includes(key)
          ? [el("span", { class: "count", "data-count": key })]
          : []),
      );
      if (tab === key) b.setAttribute("aria-current", "page");
      return b;
    }),
  );
  icons($("nav"));
  updateHeader();
}
function rawValue() {
  if (tab === "passages") return project.metadata.passages ?? {};
  if (tab === "selection")
    return { settings: project.settings, blueprint: project.blueprint };
  return project[tab];
}
function commitRaw() {
  if (!raw || !rawChanged) return true;
  try {
    const value = JSON.parse($("raw-text").value);
    if (
      tab === "questions"
        ? !Array.isArray(value)
        : !value || typeof value !== "object" || Array.isArray(value)
    )
      throw Error("배열 또는 객체 형식을 확인하세요.");
    const next = { ...project };
    if (tab === "passages")
      next.metadata = { ...project.metadata, passages: value };
    else if (tab === "selection") {
      next.settings = value.settings;
      next.blueprint = value.blueprint;
    } else next[tab] = value;
    project = shape(next);
    rawChanged = false;
    $("raw-error").hidden = true;
    touch();
    return true;
  } catch (e) {
    $("raw-error").textContent = e.message;
    $("raw-error").hidden = false;
    $("raw-text").focus();
    return false;
  }
}
function draw() {
  const editor = $("editor"),
    open =
      editor.dataset.tab === tab
        ? new Set(
            [...editor.querySelectorAll("details[open]")].map(
              (d) => d.querySelector("summary").textContent,
            ),
          )
        : new Set();
  editor.dataset.tab = tab;
  $("style-template-tools").hidden = tab !== "style";
  $("tab-title").textContent = tabs.find((t) => t[0] === tab)[1];
  $("form-mode").setAttribute("aria-pressed", String(!raw));
  $("raw-mode").setAttribute("aria-pressed", String(raw));
  if (raw) {
    rawChanged = false;
    const area = el("textarea", {
      id: "raw-text",
      class: "code",
      spellcheck: false,
      "aria-label": "원본 JSON",
      value: JSON.stringify(rawValue(), null, 2),
      oninput: () => {
        rawChanged = true;
        dirty = true;
        editVersion++;
        updateHeader();
      },
    });
    editor.replaceChildren(
      panel(
        area,
        el("p", {
          id: "raw-error",
          class: "error",
          hidden: true,
          role: "alert",
        }),
        btn(
          "JSON 적용",
          () => {
            if (commitRaw()) note("JSON을 적용했습니다.");
          },
          "check",
        ),
      ),
    );
  } else {
    try {
      editor.replaceChildren(...drawForm(tab, ctx()));
    } catch {
      raw = true;
      draw();
      note("이 항목의 형식을 JSON 편집기에서 확인하세요.");
      return;
    }
    for (const d of editor.querySelectorAll("details"))
      if (open.has(d.querySelector("summary").textContent)) d.open = true;
  }
  icons(editor);
}
function updateZoomControls() {
  const has = pages.length > 0;
  $("zoom-out").disabled = !has || previewZoom <= minZoom;
  $("zoom-in").disabled = !has || previewZoom >= maxZoom;
  $("zoom-fit").disabled = !has;
  $("zoom-fit").textContent = previewZoom + "%";
  $("zoom-fit").setAttribute(
    "aria-label",
    "페이지 맞춤 (현재 " + previewZoom + "%)",
  );
  $("paper-scroll").style.setProperty(
    "--paper-scale",
    String(previewZoom / 100),
  );
}
function setZoom(percent) {
  if (!pages.length) return;
  const viewport = $("paper-scroll");
  const paper = $("paper");
  const before = paper.getBoundingClientRect();
  const bounds = viewport.getBoundingClientRect();
  const centerX = bounds.left + viewport.clientWidth / 2;
  const centerY = bounds.top + viewport.clientHeight / 2;
  previewZoom = Math.min(maxZoom, Math.max(minZoom, percent));
  updateZoomControls();
  if (previewZoom === 100 || !before.width || !before.height) {
    viewport.scrollTo(0, 0);
    return;
  }
  // Keep the same point on the paper at the center of the reading area.
  const after = paper.getBoundingClientRect();
  viewport.scrollBy(
    after.left +
      ((centerX - before.left) * after.width) / before.width -
      centerX,
    after.top +
      ((centerY - before.top) * after.height) / before.height -
      centerY,
  );
}
function displayPage() {
  const has = pages.length > 0;
  $("paper-scroll").hidden = !has;
  $("paper").hidden = !has;
  if (has) $("paper").src = "data:image/png;base64," + pages[page];
  else $("paper").removeAttribute("src");
  $("page-num").textContent = has ? page + 1 + " / " + pages.length : "—";
  $("prev").disabled = page === 0;
  $("next").disabled = page >= pages.length - 1;
  updateZoomControls();
}
function schedulePreview(delay = 950) {
  const version = ++previewVersion;
  clearTimeout(previewTimer);
  $("preview-note").hidden = false;
  $("preview-note").textContent = "미리보기 갱신 중…";
  previewTimer = setTimeout(() => preview(version), delay);
}
async function preview(version) {
  requestController?.abort();
  requestController = new AbortController();
  try {
    const response = await api(
      "render/preview",
      "POST",
      { project, allow_blank: true },
      requestController.signal,
    );
    const result = await response.json();
    if (version !== previewVersion) return;
    pages = result.pages;
    page = Math.min(page, Math.max(0, pages.length - 1));
    displayPage();
    $("preview-kind").textContent =
      docNames[
        project.settings.document === "bundle"
          ? "exam"
          : project.settings.document
      ] || "시험지";
    $("preview-note").hidden = !result.warning;
    if (result.warning)
      $("preview-note").textContent = "빈 양식 미리보기 · " + result.warning;
  } catch (e) {
    if (version !== previewVersion || e.name === "AbortError") return;
    pages = [];
    page = 0;
    displayPage();
    $("preview-note").textContent = e.message;
    $("preview-note").hidden = false;
  }
}
function rememberProject(id) {
  history.replaceState(
    null,
    "",
    location.pathname + location.search + (id ? "#project/" + id : ""),
  );
}
function replaceProject(data, id = null, rev = null) {
  project = shape(data);
  projectId = id;
  rememberProject(id);
  revision = rev;
  dirty = false;
  editVersion++;
  workspaceVersion++;
  index = 0;
  rawChanged = false;
  tab = "metadata";
  raw = false;
  pages = [];
  page = 0;
  previewZoom = 100;
  displayPage();
  buildNav();
  draw();
  schedulePreview(0);
}
function mayLeave() {
  return (
    !dirty ||
    confirm("저장하지 않은 변경사항이 있습니다. 현재 편집을 닫을까요?")
  );
}
function switchMode(value) {
  if (raw === value || !commitRaw()) return;
  raw = value;
  draw();
}
function authDialog(after, register = false) {
  if (account) {
    showDialog(
      "계정",
      el("p", {}, account),
      btn(
        "로그아웃",
        action(async () => {
          if (!mayLeave()) return;
          await api("auth/logout", "POST", {});
          account = null;
          modal.close();
          replaceProject(structuredClone(sample));
          note("로그아웃했습니다.");
        }),
        "user",
      ),
    );
    return;
  }
  const name = el("input", {
    autocomplete: "username",
    required: true,
    maxLength: 60,
  });
  const pass = el("input", {
    type: "password",
    required: true,
    autocomplete: register ? "new-password" : "current-password",
  });
  const form = el(
    "form",
    { class: "stack" },
    el("label", { class: "field" }, el("span", {}, "아이디"), name),
    el(
      "label",
      { class: "field" },
      el("span", {}, register ? "비밀번호 (8자 이상)" : "비밀번호"),
      pass,
    ),
    el(
      "button",
      { type: "submit", class: "primary" },
      register ? "가입하고 로그인" : "로그인",
    ),
  );
  form.addEventListener(
    "submit",
    action(async (e) => {
      e.preventDefault();
      const send = form.querySelector("button");
      send.disabled = true;
      try {
        const result = await (
          await api("auth/" + (register ? "register" : "login"), "POST", {
            username: name.value,
            password: pass.value,
          })
        ).json();
        account = result.user;
        modal.close();
        updateHeader();
        if (after) await after();
        else note("로그인했습니다.");
      } finally {
        send.disabled = false;
      }
    }),
  );
  showDialog(
    register ? "회원가입" : "로그인",
    form,
    btn(register ? "로그인으로 돌아가기" : "새 계정 만들기", () =>
      authDialog(after, !register),
    ),
  );
  name.focus();
}
async function save() {
  if (!commitRaw() || saveBusy) return;
  if (!account) {
    authDialog(save);
    return;
  }
  saveBusy = true;
  $("save").disabled = true;
  const version = editVersion,
    workspace = workspaceVersion;
  try {
    const result = await (
      await api(
        projectId ? "projects/" + projectId : "projects",
        projectId ? "PUT" : "POST",
        { project, revision },
      )
    ).json();
    if (workspaceVersion === workspace) {
      projectId = result.id;
      rememberProject(projectId);
      revision = result.revision;
      dirty = editVersion !== version;
      updateHeader();
    }
    note("내 프로젝트에 저장했습니다.");
  } catch (error) {
    if (error.status === 401) authDialog(save);
    else throw error;
  } finally {
    saveBusy = false;
    $("save").disabled = false;
  }
}
async function projects() {
  if (!account) {
    authDialog(projects);
    return;
  }
  const data = await (await api("projects")).json();
  const rows = data.projects.map((item) =>
    el(
      "div",
      { class: "list-item" },
      btn(
        item.title,
        action(async () => {
          if (!mayLeave()) return;
          const saved = await (await api("projects/" + item.id)).json();
          replaceProject(saved.project, saved.id, saved.revision);
          modal.close();
        }),
        "book",
        "",
      ),
      el(
        "div",
        { class: "row-actions" },
        btn(
          "프로젝트 삭제",
          action(async () => {
            if (!confirm("저장된 ‘" + item.title + "’ 프로젝트를 삭제할까요?"))
              return;
            await api("projects/" + item.id, "DELETE", {
              revision: item.revision,
            });
            if (projectId === item.id) {
              projectId = null;
              rememberProject(null);
              revision = null;
              dirty = true;
              updateHeader();
            }
            await projects();
          }),
          "trash",
          "icon-button",
        ),
      ),
    ),
  );
  showDialog(
    "내 프로젝트",
    ...(rows.length
      ? rows
      : [el("p", { class: "empty" }, "저장한 프로젝트가 없습니다.")]),
  );
}
function newDialog() {
  const start = (blank) => {
    if (!mayLeave()) return;
    const data = structuredClone(sample);
    if (blank) {
      Object.assign(data, {
        metadata: { language: "ko" },
        questions: [],
        style: {},
        blueprint: { quotas: [] },
        figures: {},
      });
    }
    replaceProject(data);
    modal.close();
  };
  showDialog(
    "새 시험지",
    btn("빈 시험지", () => start(true), "plus"),
    btn("예제에서 시작", () => start(false), "book"),
  );
}
async function styleTemplates() {
  if (!commitRaw()) return;
  if (!account) {
    authDialog(styleTemplates);
    return;
  }
  const loading = el("p", { class: "muted" }, "불러오는 중…");
  showDialog("내 스타일 템플릿", loading);
  let templates;
  try {
    ({ templates } = await (await api("style-templates")).json());
  } catch (error) {
    if (error.status === 401 && modal.open && loading.isConnected) {
      authDialog(styleTemplates);
      return;
    }
    throw error;
  }
  if (!modal.open || !loading.isConnected) return;
  const content = [];
  if (templates.length) {
    let selected;
    const choose = field(
      "저장된 템플릿",
      "",
      (id) => {
        selected = templates.find((item) => item.id === id);
        for (const button of buttons) button.disabled = !selected;
      },
      {
        choices: [["", "템플릿 선택"], ...templates.map((t) => [t.id, t.name])],
      },
    );
    const buttons = [
      btn(
        "적용",
        action(async () => {
          const template = await (
            await api("style-templates/" + selected.id)
          ).json();
          if (!modal.open || !choose.isConnected) return;
          project.style = template.style;
          touch();
          draw();
          modal.close();
          note("‘" + template.name + "’ 스타일을 적용했습니다.");
        }),
        "check",
        "primary",
      ),
      btn(
        "현재 스타일로 갱신",
        action(async () => {
          if (
            !confirm(
              "‘" + selected.name + "’ 템플릿을 현재 스타일로 갱신할까요?",
            )
          )
            return;
          await api("style-templates/" + selected.id, "PUT", {
            style: project.style,
            revision: selected.revision,
          });
          if (modal.open && choose.isConnected) modal.close();
          note("스타일 템플릿을 갱신했습니다.");
        }),
        "save",
      ),
      btn(
        "삭제",
        action(async () => {
          if (!confirm("‘" + selected.name + "’ 템플릿을 삭제할까요?")) return;
          await api("style-templates/" + selected.id, "DELETE", {
            revision: selected.revision,
          });
          if (modal.open && choose.isConnected) await styleTemplates();
        }),
        "trash",
      ),
    ];
    for (const button of buttons) button.disabled = true;
    content.push(choose, el("div", { class: "toolbar" }, ...buttons));
  }
  const name = el("input", { maxLength: 80, required: true });
  const form = el(
    "form",
    { class: "stack" },
    el("label", { class: "field" }, el("span", {}, "새 템플릿 이름"), name),
    el(
      "button",
      { type: "submit", class: "btn" },
      icon("save"),
      "현재 스타일 저장",
    ),
  );
  form.addEventListener(
    "submit",
    action(async (event) => {
      event.preventDefault();
      const submit = form.querySelector("button");
      submit.disabled = true;
      try {
        await api("style-templates", "POST", {
          name: name.value,
          style: project.style,
        });
        if (modal.open && form.isConnected) modal.close();
        note("스타일 템플릿을 저장했습니다.");
      } finally {
        submit.disabled = false;
      }
    }),
  );
  showDialog("내 스타일 템플릿", ...content, form);
}
function choosePart(key, fn) {
  return field("파일 종류", key, fn, {
    choices: Object.entries(parts).map(([k, [name]]) => [k, name]),
  });
}
function parseBank(text) {
  try {
    const json = JSON.parse(text);
    if (Array.isArray(json)) return json;
  } catch {}
  return text.split(/\r?\n/).flatMap((line, i) => {
    if (!line.trim()) return [];
    try {
      return [JSON.parse(line)];
    } catch {
      throw Error(i + 1 + "번째 줄의 JSON을 확인하세요.");
    }
  });
}
function transfer(importing) {
  if (!commitRaw()) return;
  let key = "project";
  const filename = el(
    "p",
    { class: "muted" },
    baseName() + "." + parts[key][1],
  );
  const type = choosePart(key, (v) => {
    key = v;
    filename.textContent = baseName() + "." + parts[key][1];
  });
  const selectedName = el("span", {
    class: "muted asset-name",
    role: "status",
  });
  const input = el("input", {
    type: "file",
    hidden: true,
    "aria-label": "구성 파일",
    onchange: () => {
      selectedName.textContent = input.files[0]?.name ?? "";
    },
  });
  const go = btn(
    importing ? "불러오기" : "내려받기",
    action(async () => {
      if (importing) {
        const file = input.files[0];
        if (!file) throw Error("파일을 선택하세요.");
        if (file.size > 24 * 1024 ** 2)
          throw Error("파일 크기는 최대 24 MB입니다.");
        const text = (await file.text()).replace(/^\uFEFF/, "");
        const data = key === "questions" ? parseBank(text) : JSON.parse(text);
        if (key === "project") {
          shape(data);
          if (!mayLeave()) return;
          replaceProject(data);
          dirty = true;
          updateHeader();
        } else {
          project = shape({ ...project, [key]: data });
          tab = key === "blueprint" || key === "settings" ? "selection" : key;
          index = 0;
          buildNav();
          draw();
          touch();
        }
        modal.close();
        note("불러왔습니다.");
      } else {
        const text =
          key === "questions"
            ? project.questions.map((q) => JSON.stringify(q)).join("\n")
            : JSON.stringify(
                key === "project" ? project : project[key],
                null,
                2,
              );
        saveFile(
          new Blob([text + "\n"], {
            type:
              key === "questions" ? "application/x-ndjson" : "application/json",
          }),
          filename.textContent,
        );
        modal.close();
      }
    }),
    importing ? "folder-open" : "download",
    "primary",
  );
  showDialog(
    importing ? "구성 불러오기" : "구성 내보내기",
    type,
    importing
      ? el(
          "div",
          { class: "import-picker" },
          input,
          btn(
            "파일 선택",
            () => input.click(),
            "folder-open",
            "btn file-picker",
          ),
          selectedName,
        )
      : filename,
    go,
  );
}
async function verify() {
  if (!commitRaw()) return;
  showDialog("출제 결과", el("p", { class: "muted" }, "확인 중…"));
  const r = await (await api("render/check", "POST", { project })).json();
  const list = r.questions.map((q) =>
    el(
      "li",
      {},
      (q.id || "원본 " + q.position + "번") +
        " · " +
        (q.points ?? "미지정") +
        "점",
    ),
  );
  showDialog(
    "출제 결과",
    headingText(r.count + "문항 · " + r.points + "점"),
    el(
      "p",
      { class: "muted" },
      "배점 미지정 " +
        r.unscored +
        "개 · 정답 미입력 " +
        r.missing_answers.length +
        "개",
    ),
    el("ol", {}, ...list),
  );
}
const headingText = (t) => el("h3", {}, t);
function generate() {
  if (!commitRaw()) return;
  const go = btn(
    "생성 후 내려받기",
    action(async () => {
      go.disabled = true;
      go.textContent = "생성 중…";
      try {
        const name = baseName(),
          kind = project.settings.document || "exam";
        const r = await api("render/download", "POST", {
          project,
          allow_blank: true,
        });
        const blank = r.headers.get("X-Exam-Blank-Template") === "1";
        const blob = await r.blob();
        saveFile(
          blob,
          name +
            "." +
            kind +
            (blank ? ".blank" : "") +
            (r.headers.get("content-type").includes("pdf") ? ".pdf" : ".zip"),
        );
        modal.close();
        note(
          blank
            ? "출제 내용을 확인하세요. 빈 양식을 내려받았습니다."
            : "다운로드를 시작했습니다.",
        );
      } finally {
        go.disabled = false;
        go.textContent = "생성 후 내려받기";
      }
    }),
    "download",
    "primary",
  );
  showDialog("시험지 생성", fields(...outputFields(ctx())), go);
}
async function init() {
  icons();
  const [start, session] = await Promise.all([
    api("start").then((r) => r.json()),
    api("session").then((r) => r.json()),
  ]);
  sample = start.sample;
  defaults = start.defaults;
  account = session.user;
  const linkedId = /^#project\/([0-9a-f]{24})$/.exec(location.hash)?.[1];
  let saved;
  if (account && linkedId) {
    try {
      saved = await (await api("projects/" + linkedId)).json();
    } catch (error) {
      if (![404, 401].includes(error.status)) throw error;
    }
  }
  if (saved) replaceProject(saved.project, saved.id, saved.revision);
  else replaceProject(structuredClone(sample));
  const handlers = {
    new: newDialog,
    projects,
    "style-templates": styleTemplates,
    account: () => authDialog(),
    "project-title": projects,
    save,
    generate,
    import: () => transfer(true),
    export: () => transfer(false),
    "form-mode": () => switchMode(false),
    "raw-mode": () => switchMode(true),
    refresh: () => {
      if (commitRaw()) schedulePreview(0);
    },
    "zoom-out": () => setZoom(previewZoom - zoomStep),
    "zoom-in": () => setZoom(previewZoom + zoomStep),
    "zoom-fit": () => setZoom(100),
    prev: () => {
      if (page > 0) {
        page--;
        displayPage();
        $("paper-scroll").scrollTo(0, 0);
      }
    },
    next: () => {
      if (page + 1 < pages.length) {
        page++;
        displayPage();
        $("paper-scroll").scrollTo(0, 0);
      }
    },
    "close-modal": () => modal.close(),
  };
  for (const [id, fn] of Object.entries(handlers))
    $(id).addEventListener("click", action(fn));
  modal.addEventListener("close", () => {
    if (!rawChanged) draw();
  });
  for (const [id, title] of [
    ["import", "불러오기"],
    ["export", "내보내기"],
    ["save", "저장"],
  ])
    $(id).setAttribute("aria-label", title);
  window.addEventListener("beforeunload", (e) => {
    if (dirty) {
      e.preventDefault();
      e.returnValue = "";
    }
  });
}
init().catch((e) => {
  fail(e);
  $("preview-note").textContent = "서비스에 연결할 수 없습니다.";
});
