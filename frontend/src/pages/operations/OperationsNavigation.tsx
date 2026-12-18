const links = [
  ["Overview", "/operations"], ["Gig marketplace", "/operations/gigs"],
  ["Consultant sourcing", "/operations/sourcing"], ["Licences & devices", "/operations/licensing"],
  ["Subscriptions & billing", "/operations/billing"], ["Notifications", "/operations/comms"], ["Community & support", "/operations/community"],
  ["Analytics & reports", "/operations/analytics"],
] as const;
export default function OperationsNavigation({ currentPath }: { currentPath: string }) {
  return <nav aria-label="Operations navigation" className="flex flex-wrap gap-2">{links.map(([label,path]) =>
    <a key={path} href={path} aria-current={currentPath===path?"page":undefined}
      className={`rounded-lg px-3 py-2 text-sm ${currentPath===path?"bg-slate-900 text-white":"bg-slate-100 text-slate-700 hover:bg-slate-200"}`}>{label}</a>)}</nav>;
}
