// Tiny, safe markdown renderer (bold, italic, bullet lists). React escapes all text.
function inline(text) {
  return text.split(/(\*\*[^*]+\*\*|\*[^*\s][^*]*\*)/g).map((p, i) => {
    if (p.startsWith("**") && p.endsWith("**")) return <strong key={i}>{p.slice(2, -2)}</strong>;
    if (p.startsWith("*") && p.endsWith("*") && p.length > 2) return <em key={i}>{p.slice(1, -1)}</em>;
    return p;
  });
}

export default function Markdown({ text = "" }) {
  const blocks = [];
  text.split("\n").forEach((line) => {
    if (line.startsWith("- ")) {
      const last = blocks[blocks.length - 1];
      if (last?.type === "ul") last.items.push(line.slice(2));
      else blocks.push({ type: "ul", items: [line.slice(2)] });
    } else if (line.trim()) blocks.push({ type: "p", text: line });
  });
  return (
    <div className="md">
      {blocks.map((b, i) =>
        b.type === "ul"
          ? <ul key={i}>{b.items.map((it, j) => <li key={j}>{inline(it)}</li>)}</ul>
          : <p key={i}>{inline(b.text)}</p>)}
    </div>
  );
}
