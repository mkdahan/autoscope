import type { ReactNode } from "react";
import { FieldGuide } from "../api";

export function HoverTip(props: {
  missing?: boolean;
  guide?: FieldGuide | null;
  children: ReactNode;
}) {
  const g = props.guide;
  return (
    <div className={`tip ${props.missing ? "missing" : ""}`}>
      {props.children}
      {g && (
        <div className="tip-bubble" role="tooltip">
          <b>{g.title}</b>
          <p>{g.body}</p>
          {g.links.length > 0 && (
            <div className="tip-links">
              {g.links.map((l) => (
                <a key={l.url} href={l.url} target="_blank" rel="noreferrer">
                  {l.name}
                </a>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
