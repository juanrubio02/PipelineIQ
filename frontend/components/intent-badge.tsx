type Intent = "HIGH" | "MEDIUM" | "LOW" | null;

const badgeStyles: Record<Exclude<Intent, null>, string> = {
  HIGH: "bg-red-50 text-red-700 ring-red-200",
  MEDIUM: "bg-yellow-50 text-yellow-700 ring-yellow-200",
  LOW: "bg-green-50 text-green-700 ring-green-200"
};

export function IntentBadge({ intent }: { intent: Intent }) {
  if (!intent) {
    return (
      <span className="inline-flex items-center rounded-full bg-slate-100 px-2.5 py-1 text-xs font-semibold text-slate-500 ring-1 ring-inset ring-slate-200">
        Unknown
      </span>
    );
  }

  return (
    <span
      className={`inline-flex items-center rounded-full px-2.5 py-1 text-xs font-semibold ring-1 ring-inset ${badgeStyles[intent]}`}
    >
      {intent}
    </span>
  );
}
