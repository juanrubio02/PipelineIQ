type ActionLabel = "Contact immediately" | "Follow up" | "Nurture / ignore" | null;

const badgeStyles: Record<Exclude<ActionLabel, null>, string> = {
  "Contact immediately": "bg-red-50 text-red-700 ring-red-200",
  "Follow up": "bg-yellow-50 text-yellow-700 ring-yellow-200",
  "Nurture / ignore": "bg-slate-100 text-slate-600 ring-slate-200"
};

export function ActionBadge({ action }: { action: ActionLabel }) {
  if (!action) {
    return (
      <span className="inline-flex items-center rounded-full bg-slate-100 px-2.5 py-1 text-xs font-semibold text-slate-500 ring-1 ring-inset ring-slate-200">
        Unknown
      </span>
    );
  }

  return (
    <span
      className={`inline-flex items-center rounded-full px-2.5 py-1 text-xs font-semibold ring-1 ring-inset ${badgeStyles[action]}`}
    >
      {getDisplayAction(action)}
    </span>
  );
}

export function getDisplayAction(action: ActionLabel): string {
  if (action === "Nurture / ignore") {
    return "Nurture";
  }

  return action ?? "Unknown";
}
