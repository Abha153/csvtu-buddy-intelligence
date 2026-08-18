export default function Loader({ full }) {
  const spinner = (
    <div className="flex items-center gap-3 text-muted">
      <div className="h-5 w-5 animate-spin rounded-full border-2 border-brand-100 border-t-brand-500" />
      <span className="text-sm">Loading…</span>
    </div>
  );

  if (full) {
    return <div className="flex h-full min-h-[40vh] w-full items-center justify-center">{spinner}</div>;
  }
  return spinner;
}
