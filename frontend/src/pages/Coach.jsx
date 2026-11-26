import { useEffect, useRef, useState } from "react";
import { Bot, Send, Sparkles, User } from "lucide-react";
import api, { errorMessage } from "../api";
import Markdown from "../components/Markdown.jsx";

export default function Coach() {
  const [messages, setMessages] = useState([]);
  const [suggestions, setSuggestions] = useState([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [source, setSource] = useState("");
  const end = useRef();

  useEffect(() => {
    api.get("/coach/").then(({ data }) => {
      setSuggestions(data.suggestions);
      setMessages([{ role: "assistant", content: `Hi ${data.name}! 👋 I'm your AI career coach.\n${data.insight}\nWhat would you like to work on?` }]);
    }).catch((e) => setMessages([{ role: "assistant", content: errorMessage(e) }]));
  }, []);
  useEffect(() => { end.current?.scrollIntoView({ behavior: "smooth" }); }, [messages, busy]);

  const send = async (text) => {
    const msg = (text ?? input).trim();
    if (!msg || busy) return;
    const history = messages.slice(1);
    setMessages((m) => [...m, { role: "user", content: msg }]);
    setInput(""); setBusy(true);
    try {
      const { data } = await api.post("/coach/", { message: msg, history });
      setSource(data.source);
      setMessages((m) => [...m, { role: "assistant", content: data.reply }]);
    } catch (e) {
      setMessages((m) => [...m, { role: "assistant", content: errorMessage(e) }]);
    } finally { setBusy(false); }
  };

  return (
    <div className="chat">
      <div className="page-head">
        <div><h1><Sparkles size={22} className="grad-icon" /> AI Career Coach</h1>
          <p className="muted">Personalised answers based on your skills, target role and progress.</p></div>
        {source && <span className="badge">{source === "claude" ? "Powered by Claude" : "Built-in coach"}</span>}
      </div>
      <div className="chat-window">
        {messages.map((m, i) => (
          <div key={i} className={`bubble-row ${m.role}`}>
            <span className="bubble-avatar">{m.role === "user" ? <User size={16} /> : <Bot size={16} />}</span>
            <div className="bubble"><Markdown text={m.content} /></div>
          </div>
        ))}
        {busy && <div className="bubble-row assistant"><span className="bubble-avatar"><Bot size={16} /></span>
          <div className="bubble typing"><i /><i /><i /></div></div>}
        <div ref={end} />
      </div>
      <div className="suggest-row">
        {suggestions.map((s) => <button key={s} className="chip suggest" onClick={() => send(s)}>{s}</button>)}
      </div>
      <form className="composer" onSubmit={(e) => { e.preventDefault(); send(); }}>
        <input value={input} onChange={(e) => setInput(e.target.value)} placeholder="Ask about skill gaps, jobs, free courses, resume…" aria-label="Message" />
        <button className="send" disabled={busy || !input.trim()} aria-label="Send"><Send size={18} /></button>
      </form>
    </div>
  );
}
