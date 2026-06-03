import type { Citation } from "@/lib/api";
import { formatNumber } from "@/lib/format";

export function CitationList({ citations }: { citations: Citation[] }) {
  if (citations.length === 0) {
    return <p className="muted">Aucune citation disponible.</p>;
  }

  return (
    <ul className="citation-list">
      {citations.map((item) => (
        <li key={item.citation_id + ":" + (item.chunk_id ?? "none")} className="citation-item">
          <p className="citation-head">
            <span className="citation-id">{item.citation_id}</span>
            <span className="citation-meta">{item.source_domain}</span>
            <span className="citation-meta">{item.doc_type ?? "document"}</span>
            <span className="citation-meta">score {formatNumber(item.score)}</span>
          </p>
          <p className="citation-text">{item.excerpt}</p>
        </li>
      ))}
    </ul>
  );
}
