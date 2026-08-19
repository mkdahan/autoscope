/** Bold-red the part a buyer must not miss (explicit action, or the clause after an em dash). */
export function ActionText(props: { text: string; action?: string | null; className?: string }) {
  const action = (props.action || "").trim();
  if (action) {
    return (
      <span className={props.className}>
        {props.text}{" "}
        <strong className="hl-action">{action}</strong>
      </span>
    );
  }
  const match = props.text.match(/^(.*?)\s+[—–]\s+(.+)$/s);
  if (!match) {
    return <span className={props.className}>{props.text}</span>;
  }
  return (
    <span className={props.className}>
      {match[1]} — <strong className="hl-action">{match[2]}</strong>
    </span>
  );
}
