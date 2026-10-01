import { useState, useRef, useEffect, useCallback } from "react";

const STORAGE_KEY = "docbot-knowledge-base";
const DOCS_META_KEY = "docbot-documents-meta";

const COLORS = {
  bg: "#0a0a0f",
  surface: "#111118",
  card: "#16161f",
  border: "#1e1e2e",
  accent: "#6366f1",
  accentGlow: "#6366f133",
  accentHover: "#818cf8",
  success: "#22c55e",
  warning: "#f59e0b",
  error: "#ef4444",
  text: "#e2e8f0",
  textMuted: "#64748b",
  textDim: "#334155",
};

const STYLE = `
  @import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;500;600;700;800&family=DM+Sans:ital,opsz,wght@0,9..40,300;0,9..40,400;0,9..40,500;1,9..40,300&display=swap');
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { background: ${COLORS.bg}; font-family: 'DM Sans', sans-serif; color: ${COLORS.text}; }
  ::-webkit-scrollbar { width: 4px; }
  ::-webkit-scrollbar-track { background: transparent; }
  ::-webkit-scrollbar-thumb { background: ${COLORS.border}; border-radius: 2px; }
  .pulse { animation: pulse 2s infinite; }
  @keyframes pulse { 0%,100%{opacity:1} 50%{opacity:0.4} }
  @keyframes fadeIn { from{opacity:0;transform:translateY(8px)} to{opacity:1;transform:translateY(0)} }
  @keyframes slideIn { from{opacity:0;transform:translateX(-12px)} to{opacity:1;transform:translateX(0)} }
  @keyframes spin { to{transform:rotate(360deg)} }
  .fade-in { animation: fadeIn 0.3s ease forwards; }
  .slide-in { animation: slideIn 0.3s ease forwards; }
  .spinner { animation: spin 0.8s linear infinite; }
  @keyframes shimmer {
    0% { background-position: -200% 0; }
    100% { background-position: 200% 0; }
  }
  .shimmer {
    background: linear-gradient(90deg, ${COLORS.card} 25%, ${COLORS.border} 50%, ${COLORS.card} 75%);
    background-size: 200% 100%;
    animation: shimmer 1.5s infinite;
  }
`;

async function callClaude(messages, systemPrompt, fileData = null) {
  const msgs = fileData
    ? [{ role: "user", content: [
        { type: "document", source: { type: "base64", media_type: fileData.type, data: fileData.data } },
        { type: "text", text: messages[0].content }
      ]}]
    : messages;

  const res = await fetch("https://api.anthropic.com/v1/messages", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      model: "claude-sonnet-4-20250514",
      max_tokens: 1000,
      system: systemPrompt,
      messages: msgs,
    }),
  });
  const data = await res.json();
  return data.content?.map(b => b.text || "").join("") || "";
}

async function callClaudeWithImage(imageData, imageType, textPrompt, systemPrompt) {
  const res = await fetch("https://api.anthropic.com/v1/messages", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      model: "claude-sonnet-4-20250514",
      max_tokens: 1000,
      system: systemPrompt,
      messages: [{ role: "user", content: [
        { type: "image", source: { type: "base64", media_type: imageType, data: imageData } },
        { type: "text", text: textPrompt }
      ]}],
    }),
  });
  const data = await res.json();
  return data.content?.map(b => b.text || "").join("") || "";
}

function fileToBase64(file) {
  return new Promise((res, rej) => {
    const r = new FileReader();
    r.onload = () => res(r.result.split(",")[1]);
    r.onerror = rej;
    r.readAsDataURL(file);
  });
}

function fileToText(file) {
  return new Promise((res, rej) => {
    const r = new FileReader();
    r.onload = () => res(r.result);
    r.onerror = rej;
    r.readAsText(file);
  });
}

const EXTRACT_SYSTEM = `You are a document intelligence engine. Your ONLY job is to extract ALL information from the provided document and return it as a clean JSON object. 

Rules:
- Extract EVERYTHING: dates, names, rooms, schedules, events, allocations, tables, lists, policies, contact info, etc.
- Infer semantic structure: group related data logically (e.g., "events", "rooms", "contacts", "rules")
- Preserve ALL data — do not summarize or omit anything
- Output ONLY valid JSON. No markdown, no explanation, no backticks
- Use descriptive keys. Nest data naturally
- For tables/schedules: represent each row as an object in an array
- Detect the document type and include a "documentType" field
- Include a "summary" field: 1–2 sentences describing the document`;

const CHAT_SYSTEM = `You are an intelligent assistant with access to a structured knowledge base built from uploaded documents. Answer questions accurately using only the provided knowledge.

Rules:
- Be precise and direct. Use data from the knowledge base
- If information is in the knowledge base, always answer from it
- Format responses cleanly: use bullet points, tables, or prose as appropriate
- If something is NOT in the knowledge base, say so clearly
- Never make up information
- When referencing specific items (events, rooms, etc.), include all relevant details like dates, times, locations`;

export default function App() {
  const [tab, setTab] = useState("chat");
  const [docs, setDocs] = useState([]);
  const [knowledgeBase, setKnowledgeBase] = useState({});
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [isDragging, setIsDragging] = useState(false);
  const [processingFile, setProcessingFile] = useState(null);
  const chatEndRef = useRef(null);
  const fileInputRef = useRef(null);

  useEffect(() => {
    (async () => {
      try {
        const kb = await window.storage.get(STORAGE_KEY);
        const meta = await window.storage.get(DOCS_META_KEY);
        if (kb) setKnowledgeBase(JSON.parse(kb.value));
        if (meta) setDocs(JSON.parse(meta.value));
      } catch (_) {}
    })();
  }, []);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const saveKB = async (kb, docsMeta) => {
    await window.storage.set(STORAGE_KEY, JSON.stringify(kb));
    await window.storage.set(DOCS_META_KEY, JSON.stringify(docsMeta));
  };

  const processFile = useCallback(async (file) => {
    setProcessingFile(file.name);
    const docId = `doc_${Date.now()}`;
    const ext = file.name.split(".").pop().toLowerCase();
    const isImage = ["jpg","jpeg","png","gif","webp"].includes(ext);
    const isPdf = ext === "pdf";
    const isText = ["txt","md","csv","json","html","xml"].includes(ext);

    let extracted = null;
    try {
      if (isPdf) {
        const b64 = await fileToBase64(file);
        const raw = await callClaude(
          [{ role: "user", content: "Extract all information from this document." }],
          EXTRACT_SYSTEM,
          { type: "application/pdf", data: b64 }
        );
        extracted = JSON.parse(raw.replace(/```json|```/g, "").trim());
      } else if (isImage) {
        const b64 = await fileToBase64(file);
        const mime = `image/${ext === "jpg" ? "jpeg" : ext}`;
        const raw = await callClaudeWithImage(b64, mime, "Extract all information from this image.", EXTRACT_SYSTEM);
        extracted = JSON.parse(raw.replace(/```json|```/g, "").trim());
      } else if (isText) {
        const text = await fileToText(file);
        const raw = await callClaude(
          [{ role: "user", content: `Extract all information from this document:\n\n${text}` }],
          EXTRACT_SYSTEM
        );
        extracted = JSON.parse(raw.replace(/```json|```/g, "").trim());
      } else {
        // Try as text for xlsx/docx etc, or fallback
        try {
          const b64 = await fileToBase64(file);
          const raw = await callClaude(
            [{ role: "user", content: "Extract all information from this document." }],
            EXTRACT_SYSTEM,
            { type: "application/pdf", data: b64 }
          );
          extracted = JSON.parse(raw.replace(/```json|```/g, "").trim());
        } catch (_) {
          const text = await fileToText(file);
          const raw = await callClaude(
            [{ role: "user", content: `Extract all information:\n\n${text}` }],
            EXTRACT_SYSTEM
          );
          extracted = JSON.parse(raw.replace(/```json|```/g, "").trim());
        }
      }

      const newKB = { ...knowledgeBase, [docId]: extracted };
      const newDoc = {
        id: docId,
        name: file.name,
        type: extracted.documentType || ext.toUpperCase(),
        summary: extracted.summary || "Document processed",
        addedAt: new Date().toISOString(),
        size: (file.size / 1024).toFixed(1) + " KB",
        keys: Object.keys(extracted).filter(k => !["documentType","summary"].includes(k)),
      };
      const newDocs = [...docs, newDoc];

      setKnowledgeBase(newKB);
      setDocs(newDocs);
      await saveKB(newKB, newDocs);

      setMessages(prev => [...prev, {
        role: "assistant",
        content: `✅ **${file.name}** has been processed and added to the knowledge base.\n\n**What I learned:** ${extracted.summary || "Data extracted successfully."}\n\n**Data categories extracted:** ${newDoc.keys.join(", ")}`,
        id: Date.now(),
      }]);
      setTab("chat");
    } catch (err) {
      setMessages(prev => [...prev, {
        role: "assistant",
        content: `❌ Failed to process **${file.name}**. Please try again or check the file format.`,
        id: Date.now(),
        error: true,
      }]);
    }
    setProcessingFile(null);
  }, [knowledgeBase, docs]);

  const handleFiles = useCallback((files) => {
    Array.from(files).forEach(f => processFile(f));
  }, [processFile]);

  const handleDrop = (e) => {
    e.preventDefault();
    setIsDragging(false);
    handleFiles(e.dataTransfer.files);
  };

  const handleChat = async () => {
    if (!input.trim() || isLoading) return;
    const userMsg = { role: "user", content: input.trim(), id: Date.now() };
    setMessages(prev => [...prev, userMsg]);
    setInput("");
    setIsLoading(true);

    try {
      const kbStr = JSON.stringify(knowledgeBase, null, 2);
      const kbContext = Object.keys(knowledgeBase).length > 0
        ? `KNOWLEDGE BASE:\n${kbStr}\n\nDocuments loaded: ${docs.map(d => d.name).join(", ")}`
        : "The knowledge base is currently empty. Ask the user to upload documents.";

      const res = await callClaude(
        [{ role: "user", content: userMsg.content }],
        `${CHAT_SYSTEM}\n\n${kbContext}`
      );
      setMessages(prev => [...prev, { role: "assistant", content: res, id: Date.now() }]);
    } catch (_) {
      setMessages(prev => [...prev, {
        role: "assistant",
        content: "Sorry, I encountered an error. Please try again.",
        id: Date.now(),
        error: true,
      }]);
    }
    setIsLoading(false);
  };

  const removeDoc = async (docId) => {
    const newKB = { ...knowledgeBase };
    delete newKB[docId];
    const newDocs = docs.filter(d => d.id !== docId);
    setKnowledgeBase(newKB);
    setDocs(newDocs);
    await saveKB(newKB, newDocs);
  };

  const formatMsg = (text) => {
    return text
      .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
      .replace(/\*(.*?)\*/g, '<em>$1</em>')
      .replace(/^- (.+)$/gm, '<li>$1</li>')
      .replace(/(<li>.*<\/li>)/s, '<ul style="padding-left:1.2em;margin:0.4em 0">$1</ul>')
      .replace(/\n/g, '<br/>');
  };

  return (
    <>
      <style>{STYLE}</style>
      <div style={{ display:"flex", flexDirection:"column", height:"100vh", background:COLORS.bg, fontFamily:"'DM Sans', sans-serif" }}>
        {/* Header */}
        <div style={{ padding:"0 24px", height:60, display:"flex", alignItems:"center", justifyContent:"space-between", borderBottom:`1px solid ${COLORS.border}`, background:COLORS.surface, flexShrink:0 }}>
          <div style={{ display:"flex", alignItems:"center", gap:12 }}>
            <div style={{ width:32, height:32, borderRadius:8, background:`linear-gradient(135deg, ${COLORS.accent}, #8b5cf6)`, display:"flex", alignItems:"center", justifyContent:"center", fontSize:16 }}>⚡</div>
            <div>
              <div style={{ fontFamily:"'Syne', sans-serif", fontWeight:700, fontSize:15, letterSpacing:"-0.01em" }}>DocBot AI</div>
              <div style={{ fontSize:11, color:COLORS.textMuted }}>Self-learning knowledge base</div>
            </div>
          </div>
          <div style={{ display:"flex", alignItems:"center", gap:8 }}>
            <div style={{ width:7, height:7, borderRadius:"50%", background:COLORS.success, boxShadow:`0 0 6px ${COLORS.success}` }} className="pulse" />
            <span style={{ fontSize:12, color:COLORS.textMuted }}>{docs.length} doc{docs.length !== 1 ? "s" : ""} loaded</span>
          </div>
        </div>

        {/* Tabs */}
        <div style={{ display:"flex", gap:0, borderBottom:`1px solid ${COLORS.border}`, background:COLORS.surface, flexShrink:0 }}>
          {[["chat","💬 Chat"], ["upload","📁 Upload"], ["kb","🧠 Knowledge Base"]].map(([t, label]) => (
            <button key={t} onClick={() => setTab(t)} style={{
              padding:"10px 20px", background:"transparent", border:"none", cursor:"pointer",
              color: tab === t ? COLORS.accent : COLORS.textMuted,
              fontFamily:"'DM Sans', sans-serif", fontSize:13, fontWeight:500,
              borderBottom: tab === t ? `2px solid ${COLORS.accent}` : "2px solid transparent",
              transition:"all 0.2s",
            }}>{label}</button>
          ))}
        </div>

        {/* Content */}
        <div style={{ flex:1, overflow:"hidden", display:"flex", flexDirection:"column" }}>
          {/* CHAT TAB */}
          {tab === "chat" && (
            <div style={{ flex:1, display:"flex", flexDirection:"column", overflow:"hidden" }}>
              <div style={{ flex:1, overflowY:"auto", padding:"20px 24px", display:"flex", flexDirection:"column", gap:12 }}>
                {messages.length === 0 && (
                  <div style={{ display:"flex", flexDirection:"column", alignItems:"center", justifyContent:"center", height:"100%", gap:24, opacity:0.6 }}>
                    <div style={{ width:64, height:64, borderRadius:16, background:`linear-gradient(135deg, ${COLORS.accent}22, #8b5cf622)`, border:`1px solid ${COLORS.accent}33`, display:"flex", alignItems:"center", justifyContent:"center", fontSize:28 }}>🧠</div>
                    <div style={{ textAlign:"center" }}>
                      <div style={{ fontFamily:"'Syne', sans-serif", fontWeight:600, fontSize:18, marginBottom:8 }}>No conversations yet</div>
                      <div style={{ color:COLORS.textMuted, fontSize:14, lineHeight:1.6 }}>
                        {docs.length === 0 ? "Upload a document first, then ask me anything about it." : `I've learned from ${docs.length} document(s). Ask me anything!`}
                      </div>
                    </div>
                    {docs.length === 0 && (
                      <button onClick={() => setTab("upload")} style={{ padding:"10px 20px", background:`${COLORS.accent}22`, border:`1px solid ${COLORS.accent}44`, borderRadius:8, color:COLORS.accent, cursor:"pointer", fontSize:13, fontFamily:"'DM Sans', sans-serif" }}>
                        Upload a document →
                      </button>
                    )}
                  </div>
                )}
                {messages.map((msg) => (
                  <div key={msg.id} className="fade-in" style={{ display:"flex", justifyContent: msg.role === "user" ? "flex-end" : "flex-start" }}>
                    {msg.role === "assistant" && (
                      <div style={{ width:28, height:28, borderRadius:7, background:`linear-gradient(135deg, ${COLORS.accent}, #8b5cf6)`, display:"flex", alignItems:"center", justifyContent:"center", fontSize:14, marginRight:10, flexShrink:0, marginTop:2 }}>⚡</div>
                    )}
                    <div style={{
                      maxWidth:"72%", padding:"10px 14px", borderRadius: msg.role === "user" ? "14px 14px 4px 14px" : "14px 14px 14px 4px",
                      background: msg.role === "user" ? `linear-gradient(135deg, ${COLORS.accent}, #8b5cf6)` : COLORS.card,
                      border: msg.role === "assistant" ? `1px solid ${COLORS.border}` : "none",
                      fontSize:14, lineHeight:1.6,
                      color: msg.error ? COLORS.error : COLORS.text,
                    }} dangerouslySetInnerHTML={{ __html: formatMsg(msg.content) }} />
                  </div>
                ))}
                {isLoading && (
                  <div style={{ display:"flex", alignItems:"center", gap:10 }}>
                    <div style={{ width:28, height:28, borderRadius:7, background:`linear-gradient(135deg, ${COLORS.accent}, #8b5cf6)`, display:"flex", alignItems:"center", justifyContent:"center", fontSize:14 }}>⚡</div>
                    <div style={{ background:COLORS.card, border:`1px solid ${COLORS.border}`, borderRadius:"14px 14px 14px 4px", padding:"10px 16px", display:"flex", gap:5 }}>
                      {[0,1,2].map(i => <div key={i} className="pulse" style={{ width:7, height:7, borderRadius:"50%", background:COLORS.accent, animationDelay:`${i*0.2}s` }} />)}
                    </div>
                  </div>
                )}
                <div ref={chatEndRef} />
              </div>
              <div style={{ padding:"12px 24px 20px", borderTop:`1px solid ${COLORS.border}`, background:COLORS.surface }}>
                <div style={{ display:"flex", gap:10, alignItems:"flex-end" }}>
                  <textarea
                    value={input}
                    onChange={e => setInput(e.target.value)}
                    onKeyDown={e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); handleChat(); }}}
                    placeholder={docs.length > 0 ? "Ask anything about your documents..." : "Upload documents first, then ask questions..."}
                    rows={1}
                    style={{
                      flex:1, background:COLORS.card, border:`1px solid ${COLORS.border}`, borderRadius:10,
                      padding:"10px 14px", color:COLORS.text, fontFamily:"'DM Sans', sans-serif", fontSize:14,
                      resize:"none", outline:"none", lineHeight:1.5,
                      transition:"border-color 0.2s",
                    }}
                    onFocus={e => e.target.style.borderColor = COLORS.accent}
                    onBlur={e => e.target.style.borderColor = COLORS.border}
                  />
                  <button onClick={handleChat} disabled={!input.trim() || isLoading} style={{
                    width:42, height:42, borderRadius:10,
                    background: input.trim() && !isLoading ? `linear-gradient(135deg, ${COLORS.accent}, #8b5cf6)` : COLORS.card,
                    border:`1px solid ${input.trim() && !isLoading ? "transparent" : COLORS.border}`,
                    cursor: input.trim() && !isLoading ? "pointer" : "not-allowed",
                    display:"flex", alignItems:"center", justifyContent:"center", fontSize:18, flexShrink:0,
                    transition:"all 0.2s",
                  }}>
                    {isLoading ? <div className="spinner" style={{ width:16, height:16, border:`2px solid ${COLORS.accent}`, borderTopColor:"transparent", borderRadius:"50%" }} /> : "↑"}
                  </button>
                </div>
                <div style={{ fontSize:11, color:COLORS.textMuted, marginTop:6, textAlign:"center" }}>Enter to send · Shift+Enter for new line</div>
              </div>
            </div>
          )}

          {/* UPLOAD TAB */}
          {tab === "upload" && (
            <div style={{ flex:1, overflowY:"auto", padding:24 }}>
              <div
                onDragOver={e => { e.preventDefault(); setIsDragging(true); }}
                onDragLeave={() => setIsDragging(false)}
                onDrop={handleDrop}
                onClick={() => fileInputRef.current?.click()}
                style={{
                  border:`2px dashed ${isDragging ? COLORS.accent : COLORS.border}`,
                  borderRadius:16, padding:"48px 32px", textAlign:"center",
                  background: isDragging ? `${COLORS.accent}08` : COLORS.card,
                  cursor:"pointer", transition:"all 0.2s",
                  marginBottom:24,
                }}
              >
                <input ref={fileInputRef} type="file" multiple style={{ display:"none" }} onChange={e => handleFiles(e.target.files)} accept=".pdf,.txt,.md,.csv,.json,.png,.jpg,.jpeg,.webp,.html,.xml" />
                <div style={{ fontSize:40, marginBottom:16 }}>📂</div>
                <div style={{ fontFamily:"'Syne', sans-serif", fontWeight:600, fontSize:17, marginBottom:8 }}>Drop documents here</div>
                <div style={{ color:COLORS.textMuted, fontSize:13, lineHeight:1.7 }}>
                  Supports PDF, TXT, CSV, JSON, PNG, JPG, WEBP, HTML, XML<br/>
                  <span style={{ color:COLORS.accent }}>Click to browse files</span>
                </div>
              </div>

              {processingFile && (
                <div className="fade-in" style={{ background:COLORS.card, border:`1px solid ${COLORS.accent}33`, borderRadius:12, padding:"14px 18px", display:"flex", alignItems:"center", gap:14, marginBottom:16 }}>
                  <div className="spinner" style={{ width:20, height:20, border:`2px solid ${COLORS.accent}`, borderTopColor:"transparent", borderRadius:"50%", flexShrink:0 }} />
                  <div>
                    <div style={{ fontSize:13, fontWeight:500 }}>Processing <strong>{processingFile}</strong></div>
                    <div style={{ fontSize:12, color:COLORS.textMuted, marginTop:2 }}>AI is extracting and structuring all data...</div>
                  </div>
                </div>
              )}

              {docs.length > 0 && (
                <>
                  <div style={{ fontFamily:"'Syne', sans-serif", fontWeight:600, fontSize:13, color:COLORS.textMuted, letterSpacing:"0.08em", textTransform:"uppercase", marginBottom:12 }}>Loaded Documents</div>
                  <div style={{ display:"flex", flexDirection:"column", gap:10 }}>
                    {docs.map(doc => (
                      <div key={doc.id} className="slide-in" style={{ background:COLORS.card, border:`1px solid ${COLORS.border}`, borderRadius:12, padding:"14px 16px", display:"flex", gap:14, alignItems:"flex-start" }}>
                        <div style={{ width:40, height:40, borderRadius:10, background:`${COLORS.accent}18`, border:`1px solid ${COLORS.accent}30`, display:"flex", alignItems:"center", justifyContent:"center", fontSize:18, flexShrink:0 }}>
                          {doc.name.endsWith(".pdf") ? "📄" : doc.name.match(/\.(png|jpg|jpeg|webp)$/) ? "🖼️" : doc.name.endsWith(".csv") ? "📊" : "📝"}
                        </div>
                        <div style={{ flex:1, minWidth:0 }}>
                          <div style={{ fontWeight:500, fontSize:14, marginBottom:3, overflow:"hidden", textOverflow:"ellipsis", whiteSpace:"nowrap" }}>{doc.name}</div>
                          <div style={{ fontSize:12, color:COLORS.textMuted, marginBottom:6 }}>{doc.summary}</div>
                          <div style={{ display:"flex", gap:6, flexWrap:"wrap" }}>
                            {doc.keys?.slice(0,4).map(k => (
                              <span key={k} style={{ padding:"2px 8px", background:`${COLORS.accent}15`, border:`1px solid ${COLORS.accent}30`, borderRadius:4, fontSize:11, color:COLORS.accent }}>{k}</span>
                            ))}
                            {doc.keys?.length > 4 && <span style={{ padding:"2px 8px", background:COLORS.surface, borderRadius:4, fontSize:11, color:COLORS.textMuted }}>+{doc.keys.length-4} more</span>}
                          </div>
                        </div>
                        <button onClick={() => removeDoc(doc.id)} style={{ background:"transparent", border:"none", cursor:"pointer", color:COLORS.textDim, fontSize:18, padding:"0 4px", transition:"color 0.2s", lineHeight:1 }}
                          onMouseEnter={e => e.target.style.color = COLORS.error}
                          onMouseLeave={e => e.target.style.color = COLORS.textDim}>×</button>
                      </div>
                    ))}
                  </div>
                </>
              )}
            </div>
          )}

          {/* KNOWLEDGE BASE TAB */}
          {tab === "kb" && (
            <div style={{ flex:1, overflowY:"auto", padding:24 }}>
              {Object.keys(knowledgeBase).length === 0 ? (
                <div style={{ textAlign:"center", padding:"60px 0", color:COLORS.textMuted }}>
                  <div style={{ fontSize:40, marginBottom:16 }}>🧠</div>
                  <div style={{ fontFamily:"'Syne', sans-serif", fontWeight:600, fontSize:17, marginBottom:8, color:COLORS.text }}>Knowledge base is empty</div>
                  <div style={{ fontSize:14 }}>Upload documents to start building your AI knowledge base.</div>
                </div>
              ) : (
                <div style={{ display:"flex", flexDirection:"column", gap:16 }}>
                  {docs.map(doc => {
                    const data = knowledgeBase[doc.id];
                    if (!data) return null;
                    return (
                      <div key={doc.id} style={{ background:COLORS.card, border:`1px solid ${COLORS.border}`, borderRadius:14, overflow:"hidden" }}>
                        <div style={{ padding:"14px 16px", borderBottom:`1px solid ${COLORS.border}`, display:"flex", justifyContent:"space-between", alignItems:"center" }}>
                          <div>
                            <div style={{ fontFamily:"'Syne', sans-serif", fontWeight:600, fontSize:14 }}>{doc.name}</div>
                            <div style={{ fontSize:12, color:COLORS.textMuted, marginTop:2 }}>{doc.summary}</div>
                          </div>
                          <span style={{ padding:"3px 10px", background:`${COLORS.success}15`, border:`1px solid ${COLORS.success}30`, borderRadius:6, fontSize:11, color:COLORS.success }}>Active</span>
                        </div>
                        <div style={{ padding:"14px 16px" }}>
                          <pre style={{ fontSize:12, color:COLORS.textMuted, overflow:"auto", maxHeight:300, lineHeight:1.6, fontFamily:"'DM Sans', monospace" }}>
                            {JSON.stringify(data, null, 2)}
                          </pre>
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </>
  );
}
