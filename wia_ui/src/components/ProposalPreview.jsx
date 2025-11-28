import React from "react";

export default function ProposalPreview({pdfUrl}) {
  if (!pdfUrl) return <div>No proposal selected</div>;

  if (pdfUrl.startsWith("gs://")) {
    return (
      <div>
        <p>File stored at: <code>{pdfUrl}</code></p>
        <p>To view, convert to signed URL using:</p>
        <pre>gsutil signurl -d 1h key.json {pdfUrl}</pre>
      </div>
    );
  }

  return (
    <iframe
      src={pdfUrl}
      style={{width:"100%", height:"600px", border:"1px solid #ccc"}}
    />
  );
}
