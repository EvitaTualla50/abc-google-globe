import React, {useState} from "react";
import ProposalPreview from "./components/ProposalPreview";

export default function App(){
  const [token, setToken] = useState("");
  const [agentUrl, setAgentUrl] = useState(import.meta.env.VITE_AGENT_URL || "");
  const [log, setLog] = useState([]);
  const [pdfUrl, setPdfUrl] = useState("");
  const [loading, setLoading] = useState(false);
  const [query, setQuery] = useState("Generate a proposal for ACME Corp using our product suite");

  async function callAgent(body){
    setLoading(true);

    const headers = {"Content-Type":"application/json"};
    if(token) headers["Authorization"] = `Bearer ${token}`;

    try{
      const res = await fetch(agentUrl.replace(/\/+$/, "") + "/run", {
        method: "POST",
        headers,
        body: JSON.stringify(body)
      });
      const text = await res.text();
      
      let json;
      try { json = JSON.parse(text); }
      catch { json = { raw: text }; }

      setLog(prev => [{time: new Date().toISOString(), request: body, response: json}, ...prev]);

      // extract PDFs from result
      const flat = JSON.stringify(json);
      const httpMatch = flat.match(/https?:\/\/[^"']+\.pdf/);
      if(httpMatch) setPdfUrl(httpMatch[0]);
    } 
    catch (e){
      setLog(prev => [{time:new Date().toISOString(), error:String(e)}, ...prev]);
    }
    setLoading(false);
  }

  return (
    <div className="container">
      <h1>BSC WIA — UI</h1>

      <section>
        <label>Agent URL</label>
        <input value={agentUrl} onChange={e=>setAgentUrl(e.target.value)} placeholder="https://your-agent-url" />

        <label>Auth Token</label>
        <input value={token} onChange={e=>setToken(e.target.value)} placeholder="Paste identity token" />
      </section>

      <section>
        <h3>Natural Language Query</h3>
        <textarea rows="3" value={query} onChange={e=>setQuery(e.target.value)}></textarea>

        <button disabled={loading} onClick={()=>callAgent({query})}>Run Workflow</button>
        <button disabled={loading} onClick={()=>callAgent({tool:"get_dashboard_data", payload:{}})}>Test get_dashboard_data</button>
      </section>

      <section>
        <h3>Proposal Preview</h3>
        <ProposalPreview pdfUrl={pdfUrl} />
      </section>

      <section>
        <h3>Logs</h3>
        {log.map((l, i) => (
          <div key={i} className="log-item">
            <div>{l.time}</div>
            <pre>{JSON.stringify(l, null, 2)}</pre>
          </div>
        ))}
      </section>
    </div>
  );
}
