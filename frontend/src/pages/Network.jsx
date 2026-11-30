import { useCallback, useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api";
import { useAuth } from "../auth";
import { useLang } from "../i18n";
import { toast } from "../utils";
import "../styles/network-li.css";

/**
 * Network — LinkedIn-style: profile card · feed (post, like, comment) · people you may know,
 * plus a messaging dock (bottom-right) with live 1:1 chats and rooms.
 */
const hue = (s) => [...String(s || "?")].reduce((a, c) => (a * 31 + c.charCodeAt(0)) % 360, 7);
const ini = (n) => (n || "?").split(/\s+/).map((w) => w[0]).join("").slice(0, 2).toUpperCase();
const Av = ({ p, size = 40 }) => (
  <span className="nav-av" style={{ width: size, height: size, fontSize: size * 0.36, background: `hsl(${hue(p?.full_name || p?.name)} 55% 45%)` }}>
    {p?.initials || ini(p?.full_name || p?.name)}
  </span>
);
const when = (d) => {
  const diff = (Date.now() - new Date(d)) / 60000;
  if (diff < 1) return "now";
  if (diff < 60) return `${Math.floor(diff)}m`;
  if (diff < 1440) return `${Math.floor(diff / 60)}h`;
  return `${Math.floor(diff / 1440)}d`;
};
const KINDS = [
  ["update", "✍️", "Update", "আপডেট"],
  ["win", "🎉", "Got a job / win", "চাকরি / সাফল্য"],
  ["lead", "💼", "Job lead", "জব লিড"],
  ["question", "❓", "Question", "প্রশ্ন"],
  ["tip", "💡", "Tip", "টিপস"],
];
const KIND = Object.fromEntries(KINDS.map(([k, ic, en, bn]) => [k, { ic, en, bn }]));
const ICEBREAKERS = [
  ["🙏", "Ask for a referral", "রেফারেল চাও", "Hi! I'm applying for a fresher role at your company. Would you be open to referring me or telling me how the hiring works there?"],
  ["🎤", "Interview tips", "ইন্টারভিউ টিপস", "Hi! I have an interview coming up — could you share what the interview was like when you went through it?"],
  ["☕", "10-min chat", "১০ মিনিট কথা", "Hi! Could we have a quick 10-minute chat about how you got your first job? I'd really appreciate it."],
];

/* ------------------------------------------------------------------ feed */
function Composer({ user, L, onPosted }) {
  const [open, setOpen] = useState(false);
  const [text, setText] = useState("");
  const [kind, setKind] = useState("update");
  const [link, setLink] = useState("");
  const [busy, setBusy] = useState(false);
  const submit = async () => {
    if (text.trim().length < 2) return;
    setBusy(true);
    try {
      const p = await api("/api/network/posts/", { method: "POST", body: { text, kind, link } });
      onPosted(p); setText(""); setLink(""); setKind("update"); setOpen(false);
    } catch (x) { toast(x.message); }
    setBusy(false);
  };
  return (
    <div className="li-card li-composer">
      <div className="li-comp-top">
        <Av p={user} size={46} />
        {!open
          ? <button type="button" className="li-start" onClick={() => setOpen(true)}>{L ? "একটা পোস্ট শুরু করো…" : "Start a post…"}</button>
          : <textarea autoFocus value={text} onChange={(e) => setText(e.target.value)} maxLength={3000} rows={4}
            placeholder={L ? "চাকরির খবর, প্রশ্ন, টিপস বা তোমার সাফল্য শেয়ার করো…" : "Share a job lead, a question, a tip or your win…"} />}
      </div>
      <div className="li-kinds">
        {KINDS.map(([k, ic, en, bn]) => (
          <button key={k} type="button" className={kind === k && open ? "on" : ""} onClick={() => { setKind(k); setOpen(true); }}>{ic} {L ? bn : en}</button>
        ))}
      </div>
      {open && (
        <div className="li-comp-foot">
          <input value={link} onChange={(e) => setLink(e.target.value)} placeholder={L ? "লিংক (ঐচ্ছিক) — যেমন আসল জব পোস্টিং" : "Link (optional) — e.g. the real job posting"} />
          <span className="muted small">{text.length}/3000</span>
          <button type="button" className="link small" onClick={() => setOpen(false)}>{L ? "বাতিল" : "Cancel"}</button>
          <button type="button" className="btn btn-ink sm" disabled={busy || text.trim().length < 2} onClick={submit}>{busy ? "…" : L ? "পোস্ট" : "Post"}</button>
        </div>
      )}
    </div>
  );
}

function PostCard({ p, L, onChange, onDelete, onMessage }) {
  const [showC, setShowC] = useState(false);
  const [comments, setComments] = useState(null);
  const [c, setC] = useState("");
  const [more, setMore] = useState(p.text.length < 320);
  const like = async () => {
    onChange({ ...p, liked: !p.liked, likes: p.likes + (p.liked ? -1 : 1) });
    try { const r = await api(`/api/network/posts/${p.id}/like/`, { method: "POST" }); onChange({ ...p, liked: r.liked, likes: r.likes }); } catch { onChange(p); }
  };
  const openComments = async () => {
    setShowC((v) => !v);
    if (!comments) setComments((await api(`/api/network/posts/${p.id}/comments/`)).comments);
  };
  const addComment = async (e) => {
    e.preventDefault(); const t = c.trim(); if (!t) return; setC("");
    try { const x = await api(`/api/network/posts/${p.id}/comments/`, { method: "POST", body: { text: t } }); setComments((cs) => [...(cs || []), x]); onChange({ ...p, comments: p.comments + 1 }); }
    catch (x) { toast(x.message); setC(t); }
  };
  const k = KIND[p.kind] || KIND.update;
  return (
    <article className={`li-card li-post k-${p.kind}`}>
      <header>
        <Av p={p.author} size={48} />
        <div className="li-who">
          <b>{p.author.full_name}</b>
          <small>{[p.author.headline || p.author.major, p.author.university].filter(Boolean).join(" · ")}</small>
          <small>{when(p.created_at)} · <span className="li-kind">{k.ic} {L ? k.bn : k.en}</span></small>
        </div>
        {p.mine
          ? <button type="button" className="li-x" title={L ? "ডিলিট" : "Delete"} onClick={() => onDelete(p)}>🗑</button>
          : <button type="button" className="li-x msg" title={L ? "মেসেজ" : "Message"} onClick={() => onMessage(p.author)}>✉</button>}
      </header>
      <p className={`li-text ${more ? "" : "clip"}`}>{p.text}</p>
      {!more && <button type="button" className="link small" onClick={() => setMore(true)}>{L ? "…আরও দেখো" : "…see more"}</button>}
      {p.link && <a className="li-link" href={p.link} target="_blank" rel="noopener noreferrer nofollow">🔗 {(() => { try { return new URL(p.link).hostname.replace(/^www\./, ""); } catch { return p.link; } })()}</a>}
      {(p.likes > 0 || p.comments > 0) && (
        <div className="li-counts">
          {p.likes > 0 && <span>👍 {p.likes}</span>}
          {p.comments > 0 && <button type="button" onClick={openComments}>{p.comments} {L ? "কমেন্ট" : p.comments === 1 ? "comment" : "comments"}</button>}
        </div>
      )}
      <div className="li-actions">
        <button type="button" className={p.liked ? "on" : ""} onClick={like}>👍 {L ? "লাইক" : "Like"}</button>
        <button type="button" onClick={openComments}>💬 {L ? "কমেন্ট" : "Comment"}</button>
        <button type="button" onClick={() => { navigator.clipboard?.writeText(`${p.author.full_name}: ${p.text}`); toast(L ? "কপি হয়েছে" : "Copied"); }}>↗ {L ? "শেয়ার" : "Share"}</button>
      </div>
      {showC && (
        <div className="li-comments">
          <form onSubmit={addComment}><input value={c} onChange={(e) => setC(e.target.value)} maxLength={1000} placeholder={L ? "কমেন্ট লেখো…" : "Add a comment…"} /><button className="btn btn-ink sm" disabled={!c.trim()}>{L ? "পাঠাও" : "Post"}</button></form>
          {comments === null && <p className="muted small">…</p>}
          {comments?.map((x) => (
            <div key={x.id} className="li-cm"><Av p={x.author} size={30} /><div><b>{x.author.full_name}</b><small>{when(x.created_at)}</small><p>{x.text}</p></div></div>
          ))}
        </div>
      )}
    </article>
  );
}

function Feed({ user, L, onMessage }) {
  const [scope, setScope] = useState("all");
  const [posts, setPosts] = useState(null);
  const [fresh, setFresh] = useState([]);
  const [end, setEnd] = useState(false);
  const load = useCallback(async (s) => {
    setPosts(null); setFresh([]); setEnd(false);
    const r = await api(`/api/network/posts/?scope=${s}`).catch(() => ({ posts: [] }));
    setPosts(r.posts); setEnd(r.posts.length < 20);
  }, []);
  useEffect(() => { load(scope); }, [scope, load]);
  // live: check for new posts every 20 s, show a "new posts" pill like LinkedIn
  useEffect(() => {
    if (!posts) return undefined;
    const top = posts[0]?.id || 0;
    const id = setInterval(async () => {
      const r = await api(`/api/network/posts/?scope=${scope}&after=${Math.max(top, fresh[0]?.id || 0)}`).catch(() => null);
      if (r?.posts?.length) setFresh((f) => [...r.posts.filter((p) => !p.mine), ...f]);
    }, 20000);
    return () => clearInterval(id);
  }, [posts, scope, fresh]);
  const older = async () => {
    const r = await api(`/api/network/posts/?scope=${scope}&before=${posts[posts.length - 1].id}`);
    setPosts((ps) => [...ps, ...r.posts]); setEnd(r.posts.length < 20);
  };
  const change = (np) => setPosts((ps) => ps.map((x) => (x.id === np.id ? np : x)));
  const del = async (p) => { if (!confirm(L ? "পোস্টটা ডিলিট করবে?" : "Delete this post?")) return; await api(`/api/network/posts/${p.id}/`, { method: "DELETE" }); setPosts((ps) => ps.filter((x) => x.id !== p.id)); };

  return (
    <section className="li-feed">
      <Composer user={user} L={L} onPosted={(p) => setPosts((ps) => [p, ...(ps || [])])} />
      <div className="li-sort">
        <span />
        <button type="button" className={scope === "all" ? "on" : ""} onClick={() => setScope("all")}>{L ? "সবাই" : "Everyone"}</button>
        <button type="button" className={scope === "network" ? "on" : ""} onClick={() => setScope("network")}>{L ? "আমার নেটওয়ার্ক" : "My network"}</button>
      </div>
      {fresh.length > 0 && (
        <button type="button" className="li-new" onClick={() => { setPosts((ps) => [...fresh, ...ps]); setFresh([]); scrollTo({ top: 0, behavior: "smooth" }); }}>
          ↑ {fresh.length} {L ? "নতুন পোস্ট" : fresh.length === 1 ? "new post" : "new posts"}
        </button>
      )}
      {posts === null && [0, 1].map((i) => <div key={i} className="li-card li-sk" />)}
      {posts?.length === 0 && (
        <div className="li-card li-empty">
          <b>{L ? "এখনো কোনো পোস্ট নেই" : "No posts yet"}</b>
          <p className="muted">{scope === "network"
            ? (L ? "কানেকশনরা পোস্ট করলে এখানে দেখাবে। ডানদিক থেকে কানেক্ট করো।" : "Posts from your connections show up here. Connect with people on the right.")
            : (L ? "প্রথম পোস্টটা তুমিই করো — একটা জব লিড বা প্রশ্ন দিয়ে শুরু করো।" : "Be the first — share a job lead or ask a question.")}</p>
        </div>
      )}
      {posts?.map((p) => <PostCard key={p.id} p={p} L={L} onChange={change} onDelete={del} onMessage={onMessage} />)}
      {posts?.length > 0 && !end && <button type="button" className="btn btn-out li-more" onClick={older}>{L ? "আরও পোস্ট" : "Show more posts"}</button>}
    </section>
  );
}

/* ------------------------------------------------------------------ messaging dock */
function ChatWindow({ chat, L, onClose }) {
  const [msgs, setMsgs] = useState([]);
  const [text, setText] = useState("");
  const [min, setMin] = useState(false);
  const last = useRef(0);
  const box = useRef(null);
  const path = chat.kind === "dm" ? `/api/network/dm/${chat.id}/` : `/api/network/rooms/${chat.id}/`;
  useEffect(() => {
    let alive = true; last.current = 0; setMsgs([]);
    const pull = async (first) => {
      try {
        const r = await api(first ? path : `${path}?after=${last.current}`);
        if (alive && r.messages.length) { last.current = r.messages[r.messages.length - 1].id; setMsgs((m) => (first ? r.messages : [...m, ...r.messages])); }
      } catch { /* offline */ }
    };
    pull(true);
    const id = setInterval(() => pull(false), 3000);
    return () => { alive = false; clearInterval(id); };
  }, [path]);
  useEffect(() => { box.current?.scrollTo({ top: box.current.scrollHeight }); }, [msgs.length, min]);
  const send = async (e) => {
    e.preventDefault(); const t = text.trim(); if (!t) return; setText("");
    try { const m = await api(path, { method: "POST", body: { text: t } }); last.current = Math.max(last.current, m.id); setMsgs((x) => [...x, m]); }
    catch (x) { toast(x.message); setText(t); }
  };
  return (
    <div className={`li-chat ${min ? "min" : ""}`}>
      <header onClick={() => setMin((v) => !v)}>
        {chat.kind === "room" ? <span className="room-ic">#</span> : <Av p={{ full_name: chat.title }} size={30} />}
        <span className="tx"><b>{chat.title}</b><small><i className="li-dot" /> {L ? "লাইভ" : "Live"}</small></span>
        <button type="button" onClick={(e) => { e.stopPropagation(); setMin((v) => !v); }} aria-label="Minimise">{min ? "▴" : "▾"}</button>
        <button type="button" onClick={(e) => { e.stopPropagation(); onClose(); }} aria-label="Close">✕</button>
      </header>
      {!min && (
        <>
          <div className="li-msgs" ref={box}>
            {!msgs.length && <p className="muted small center">{L ? "হাই বলো 👋" : "Say hi 👋"}</p>}
            {msgs.map((m, i) => (
              <div key={m.id} className={`msg ${m.mine ? "me" : ""}`}>
                {chat.kind === "room" && !m.mine && (i === 0 || msgs[i - 1].sender.id !== m.sender.id) && <span className="who">{m.sender.full_name}</span>}
                <p>{m.text}</p><time>{when(m.created_at)}</time>
              </div>
            ))}
          </div>
          {chat.kind === "dm" && msgs.length < 2 && (
            <div className="net-ice">{ICEBREAKERS.map(([ic, en, bn, t]) => <button key={en} type="button" onClick={() => setText(t)}>{ic} {L ? bn : en}</button>)}</div>
          )}
          <form className="li-send" onSubmit={send}>
            <input value={text} onChange={(e) => setText(e.target.value)} maxLength={2000} placeholder={L ? "মেসেজ লেখো…" : "Write a message…"} />
            <button className="btn btn-ink sm" disabled={!text.trim()}>➤</button>
          </form>
        </>
      )}
    </div>
  );
}

function Dock({ ov, L, chats, setChats }) {
  const [open, setOpen] = useState(false);
  const [tab, setTab] = useState("chats");
  const openChat = (c) => { setChats((cs) => [c, ...cs.filter((x) => !(x.kind === c.kind && x.id === c.id))].slice(0, 2)); };
  return (
    <div className="li-dock">
      {chats.map((c) => <ChatWindow key={`${c.kind}${c.id}`} chat={c} L={L} onClose={() => setChats((cs) => cs.filter((x) => x !== c))} />)}
      <div className={`li-inbox ${open ? "open" : ""}`}>
        <header onClick={() => setOpen((v) => !v)}>
          <b>💬 {L ? "মেসেজিং" : "Messaging"}</b>
          {ov.unread > 0 && <em>{ov.unread}</em>}
          <span>{open ? "▾" : "▴"}</span>
        </header>
        {open && (
          <>
            <div className="li-inbox-tabs">
              <button type="button" className={tab === "chats" ? "on" : ""} onClick={() => setTab("chats")}>{L ? "চ্যাট" : "Chats"}</button>
              <button type="button" className={tab === "rooms" ? "on" : ""} onClick={() => setTab("rooms")}>{L ? "রুম" : "Rooms"}</button>
            </div>
            <div className="li-inbox-list">
              {tab === "chats" && (ov.threads.length ? ov.threads.map((t) => (
                <button key={t.id} type="button" className="net-row" onClick={() => openChat({ kind: "dm", id: t.id, title: t.full_name })}>
                  <Av p={t} size={38} /><span className="tx"><b>{t.full_name}</b><small>{t.last || `${t.major || ""}`}</small></span>
                  {t.unread > 0 && <em className="badge">{t.unread}</em>}
                </button>
              )) : <p className="net-empty">{L ? "কানেক্ট করলে এখানে চ্যাট করতে পারবে।" : "Connect with someone to start chatting."}</p>)}
              {tab === "rooms" && ov.rooms.map((r) => (
                <button key={r.slug} type="button" className="net-row" onClick={() => openChat({ kind: "room", id: r.slug, title: r.name })}>
                  <span className="room-ic">#</span><span className="tx"><b className="bn">{r.name}</b><small>{r.last || r.desc}</small></span>
                </button>
              ))}
            </div>
          </>
        )}
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------ page */
export default function Network() {
  const { user } = useAuth() || {};
  const [lang] = useLang();
  const L = lang === "bn" ? 1 : 0;
  const [ov, setOv] = useState(null);
  const [people, setPeople] = useState([]);
  const [q, setQ] = useState("");
  const [chats, setChats] = useState([]);

  const loadOv = useCallback(() => api("/api/network/").then(setOv).catch(() => {}), []);
  useEffect(() => { document.body.classList.add("on-network"); return () => document.body.classList.remove("on-network"); }, []);
  useEffect(() => { loadOv(); const id = setInterval(loadOv, 15000); return () => clearInterval(id); }, [loadOv]);
  useEffect(() => { const id = setTimeout(() => api(`/api/network/people/${q ? `?q=${encodeURIComponent(q)}` : ""}`).then(setPeople).catch(() => {}), 250); return () => clearTimeout(id); }, [q]);

  const connect = async (p) => {
    try { const r = await api(`/api/network/connect/${p.id}/`, { method: "POST", body: {} }); setPeople((ps) => ps.map((x) => (x.id === p.id ? { ...x, state: r.state } : x))); loadOv(); toast(r.state === "connected" ? `Connected with ${p.full_name}` : (L ? "রিকোয়েস্ট পাঠানো হয়েছে" : "Request sent")); }
    catch (x) { toast(x.message); }
  };
  const respond = async (r, action) => { await api(`/api/network/requests/${r.request_id}/${action}/`, { method: "POST" }); loadOv(); if (action === "accept") toast(`You and ${r.full_name} are connected`); };
  const message = (p) => {
    const connected = ov?.threads.some((t) => t.id === p.id);
    if (!connected) { toast(L ? "মেসেজ দিতে আগে কানেক্ট করো" : "Connect first to send a message"); return; }
    setChats((cs) => [{ kind: "dm", id: p.id, title: p.full_name }, ...cs.filter((x) => !(x.kind === "dm" && x.id === p.id))].slice(0, 2));
  };

  if (!ov) return <div className="page"><div className="wrap"><p className="muted">{L ? "নেটওয়ার্ক লোড হচ্ছে…" : "Loading your network…"}</p></div></div>;

  return (
    <div className="page li-page">
      <div className="li-grid">
        <aside className="li-left">
          <div className="li-card li-me">
            <div className="li-cover" />
            <Av p={user} size={72} />
            <b>{user?.full_name}</b>
            <small>{user?.headline || [user?.major, user?.university].filter(Boolean).join(" · ")}</small>
            <div className="li-me-stats">
              <span><b>{ov.connections}</b>{L ? "কানেকশন" : "Connections"}</span>
              <span><b>{ov.incoming.length}</b>{L ? "আমন্ত্রণ" : "Invitations"}</span>
            </div>
            <Link to="/portfolio" className="li-me-link">{L ? "আমার পোর্টফোলিও" : "My portfolio site"} →</Link>
          </div>
          {ov.incoming.length > 0 && (
            <div className="li-card li-inv">
              <b>{L ? "আমন্ত্রণ" : "Invitations"}</b>
              {ov.incoming.map((r) => (
                <div key={r.request_id} className="li-person">
                  <Av p={r} size={40} />
                  <span className="tx"><b>{r.full_name}</b><small>{[r.major, r.university].filter(Boolean).join(" · ")}</small>{r.note && <q>{r.note}</q>}</span>
                  <span className="acts"><button className="btn btn-ink sm" onClick={() => respond(r, "accept")}>{L ? "গ্রহণ" : "Accept"}</button><button className="link small" onClick={() => respond(r, "decline")}>{L ? "বাদ" : "Ignore"}</button></span>
                </div>
              ))}
            </div>
          )}
          <p className="small muted li-safe">🔒 {L ? "চ্যাটে কখনো NID, কার্ড নম্বর বা OTP দেবে না। চাকরির জন্য টাকা চাইলে সে প্রতারক।" : "Never share your NID, card number or OTP. Anyone asking for money for a job is a scammer."}</p>
        </aside>

        <Feed user={user} L={L} onMessage={message} />

        <aside className="li-right">
          <div className="li-card">
            <b>{L ? "যাদের চিনতে পারো" : "People you may know"}</b>
            <input className="inp" value={q} onChange={(e) => setQ(e.target.value)} placeholder={L ? "নাম, ভার্সিটি, মেজর…" : "Search name, university, major…"} />
            <div className="li-people">
              {people.slice(0, 12).map((p) => (
                <div key={p.id} className="li-person">
                  <Av p={p} size={44} />
                  <span className="tx"><b>{p.full_name}</b><small>{[p.major, p.university].filter(Boolean).join(" · ")}{p.graduation_year ? ` '${String(p.graduation_year).slice(2)}` : ""}</small>
                    <span className="net-why">
                      {user?.university && p.university === user.university && <i className="uni">🎓 {L ? "একই ভার্সিটি" : "Same university"}</i>}
                      {user?.major && p.major === user.major && <i className="major">📚 {L ? "একই মেজর" : "Same major"}</i>}
                      {user?.graduation_year && p.graduation_year && p.graduation_year < user.graduation_year && <i className="senior">⭐ {L ? "সিনিয়র" : "Senior"}</i>}
                    </span>
                  </span>
                  {p.state === "connected" ? <button className="btn btn-out sm" onClick={() => message(p)}>{L ? "মেসেজ" : "Message"}</button>
                    : p.state === "outgoing" ? <span className="small muted">{L ? "পাঠানো" : "Pending"}</span>
                    : p.state === "incoming" ? <button className="btn btn-ink sm" onClick={() => connect(p)}>{L ? "গ্রহণ" : "Accept"}</button>
                    : <button className="btn btn-out sm" onClick={() => connect(p)}>＋ {L ? "কানেক্ট" : "Connect"}</button>}
                </div>
              ))}
              {!people.length && <p className="net-empty">{L ? "কাউকে পাওয়া যায়নি।" : "No one found."}</p>}
            </div>
          </div>
        </aside>
      </div>
      <Dock ov={ov} L={L} chats={chats} setChats={setChats} />
    </div>
  );
}
