import { defaultKeymap, history, historyKeymap } from "@codemirror/commands";
import { EditorState, StateField } from "@codemirror/state";
import { Decoration, EditorView, WidgetType, keymap } from "@codemirror/view";
import { parser, Strikethrough } from "@lezer/markdown";
import katex from "katex";

// Keep the supported syntax and single-dollar boundaries in sync with markup.py.
const formula = /\$(?![\s$])((?:\\[^\n]|[^\\$\n])+?)(?<!\s)\$(?![\d$])/y;
const underline = { resolve: "Underline", mark: "UnderlineMark" };
const markdown = parser.configure([
  Strikethrough,
  {
    remove: [
      "LinkReference",
      "IndentedCode",
      "Blockquote",
      "HorizontalRule",
      "BulletList",
      "OrderedList",
      "ATXHeading",
      "HTMLBlock",
      "SetextHeading",
      "HTMLTag",
      "Entity",
      "Link",
      "Image",
      "Autolink",
    ],
    defineNodes: ["InlineMath", "Underline", "UnderlineMark"],
    parseInline: [
      {
        name: "InlineMath",
        parse(cx, next, pos) {
          if (next !== 36 || cx.char(pos - 1) === 36) return -1;
          formula.lastIndex = pos - cx.offset;
          const match = formula.exec(cx.text);
          return match
            ? cx.addElement(cx.elt("InlineMath", pos, pos + match[0].length))
            : -1;
        },
      },
      {
        name: "Underline",
        parse(cx, next, pos) {
          if (next !== 60) return -1;
          if (cx.slice(pos, pos + 3) === "<u>")
            return cx.addDelimiter(underline, pos, pos + 3, true, false);
          if (cx.slice(pos, pos + 4) === "</u>")
            return cx.addDelimiter(underline, pos, pos + 4, false, true);
          return -1;
        },
      },
    ],
  },
]);

class FormulaWidget extends WidgetType {
  constructor(latex) {
    super();
    this.latex = latex;
  }
  eq(other) {
    return this.latex === other.latex;
  }
  toDOM(view) {
    const span = document.createElement("span");
    span.className = "md-formula";
    span.title = this.latex;
    try {
      katex.render(this.latex, span, { output: "mathml", trust: false });
    } catch {
      span.textContent = "$" + this.latex + "$";
    }
    span.addEventListener("mousedown", (event) => {
      event.preventDefault();
      view.dispatch({ selection: { anchor: view.posAtDOM(span) + 1 } });
      view.focus();
    });
    return span;
  }
}

const styles = {
  StrongEmphasis: "md-bold",
  Emphasis: "md-italic",
  Strikethrough: "md-strike",
  Underline: "md-under",
  InlineCode: "md-code",
  CodeInfo: "md-language",
};
const markers = new Set([
  "EmphasisMark",
  "StrikethroughMark",
  "UnderlineMark",
  "CodeMark",
]);
const syntax = StateField.define({
  create: (state) => markdown.parse(state.doc.toString()),
  update: (tree, tr) =>
    tr.docChanged ? markdown.parse(tr.newDoc.toString()) : tree,
});

function decorate(state) {
  const ranges = [];
  const doc = state.doc;
  const caret = state.selection.main;
  state.field(syntax).iterate({
    enter({ name, from, to }) {
      if (from === to) return;
      const editingInside = caret.empty && from < caret.head && caret.head < to;
      if (styles[name]) {
        ranges.push(Decoration.mark({ class: styles[name] }).range(from, to));
      } else if (markers.has(name) && !editingInside) {
        ranges.push(Decoration.replace({}).range(from, to));
      } else if (name === "Escape") {
        ranges.push(Decoration.replace({}).range(from, from + 1));
      } else if (name === "FencedCode") {
        for (let n = doc.lineAt(from).number; n <= doc.lineAt(to).number; n++) {
          ranges.push(
            Decoration.line({ class: "md-code-line" }).range(doc.line(n).from),
          );
        }
      } else if (name === "InlineMath") {
        if (editingInside) {
          ranges.push(Decoration.mark({ class: "md-code" }).range(from, to));
        } else {
          const widget = new FormulaWidget(doc.sliceString(from + 1, to - 1));
          ranges.push(Decoration.replace({ widget }).range(from, to));
        }
      }
    },
  });
  return Decoration.set(ranges, true);
}

const presentation = StateField.define({
  create: decorate,
  update: (previous, tr) =>
    tr.docChanged || tr.selection ? decorate(tr.state) : previous,
  provide: (field) => EditorView.decorations.from(field),
});

export function createEditor(parent, value, selection, label, onChange) {
  const view = new EditorView({
    parent,
    state: EditorState.create({
      doc: value,
      selection,
      extensions: [
        syntax,
        presentation,
        history(),
        keymap.of([...historyKeymap, ...defaultKeymap]),
        EditorView.lineWrapping,
        EditorView.cspNonce.of(
          document.querySelector('meta[name="style-nonce"]').content,
        ),
        EditorView.contentAttributes.of({
          "aria-label": label,
          "aria-multiline": "true",
        }),
        EditorView.updateListener.of((update) => {
          if (update.docChanged) onChange(update.state.doc.toString());
        }),
      ],
    }),
  });
  return {
    selection() {
      return view.state.selection.main;
    },
    replace(from, to, insert, anchor, head) {
      view.dispatch({
        changes: { from, to, insert },
        selection: { anchor, head },
        scrollIntoView: true,
      });
      view.focus();
    },
    focus() {
      view.focus();
    },
    destroy() {
      view.destroy();
    },
  };
}
