import { useEffect, useState } from "react";
import { member4Api } from "../../services/member4Api";

type Props = { accessToken: string };
export default function OperationsDashboard({ accessToken }: Props) {
  const [data, setData] = useState<any>({});
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  useEffect(() => {
    let alive = true;
    Promise.all([
      member4Api.overview(accessToken), member4Api.gigPerformance(accessToken),
      member4Api.sourcingPerformance(accessToken), member4Api.revenue(accessToken),
      member4Api.notifications(accessToken), member4Api.invoices(accessToken),
    ]).then(([overview, gigs, sourcing, revenue, notifications, invoices]) => {
      if (alive) setData({ overview, gigs, sourcing, revenue, notifications, invoices });
    }).catch((e) => alive && setError(e.message)).finally(() => alive && setLoading(false));
    return () => { alive = false; };
  }, [accessToken]);
  if (loading) return <main className="p-8">Loading operations dashboard…</main>;
  if (error) return <main className="p-8"><p role="alert" className="text-red-700">{error}</p></main>;
  const cards = [
    ["Platform events", data.overview?.total_events ?? 0],
    ["Gig requests", data.gigs?.requests ?? 0],
    ["Gig fill rate", `${Math.round((data.gigs?.fill_rate ?? 0) * 100)}%`],
    ["Sourcing submissions", data.sourcing?.submissions ?? 0],
  ];
  return <main className="mx-auto max-w-7xl space-y-8 p-6">
    <header><p className="text-sm text-slate-500">TALENTRA / OPERATIONS</p><h1 className="text-3xl font-bold">Business operations</h1><p className="text-slate-600">Monitor gigs, sourcing, revenue, invoices and platform communications.</p></header>
    <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">{cards.map(([label,value]) => <article key={String(label)} className="rounded-xl border bg-white p-5 shadow-sm"><p className="text-sm text-slate-500">{label}</p><p className="mt-2 text-3xl font-semibold">{value}</p></article>)}</section>
    <section className="grid gap-6 lg:grid-cols-2">
      <article className="rounded-xl border bg-white p-5"><h2 className="text-lg font-semibold">Revenue by currency</h2>{Object.entries(data.revenue?.paid_revenue_by_currency ?? {}).map(([currency,value]) => <p key={currency} className="mt-3 flex justify-between"><span>{currency}</span><strong>{String(value)}</strong></p>)}</article>
      <article className="rounded-xl border bg-white p-5"><h2 className="text-lg font-semibold">Sourcing performance</h2><dl className="mt-3 grid grid-cols-2 gap-3">{Object.entries(data.sourcing ?? {}).map(([k,v]) => <div key={k}><dt className="text-sm capitalize text-slate-500">{k}</dt><dd className="text-xl font-semibold">{String(v)}</dd></div>)}</dl></article>
    </section>
    <section className="grid gap-6 lg:grid-cols-2">
      <article className="rounded-xl border bg-white p-5"><h2 className="text-lg font-semibold">Recent notifications</h2><ul className="mt-3 divide-y">{(data.notifications ?? []).slice(0,6).map((n:any) => <li key={n.id} className="py-3"><p className="font-medium">{n.title}</p><p className="text-sm text-slate-600">{n.body}</p></li>)}</ul></article>
      <article className="rounded-xl border bg-white p-5"><h2 className="text-lg font-semibold">Invoices</h2><ul className="mt-3 divide-y">{(data.invoices ?? []).slice(0,6).map((i:any) => <li key={i.id} className="flex justify-between py-3"><span>{i.invoice_number}</span><span className="font-medium">{i.currency} {i.amount}</span></li>)}</ul></article>
    </section>
  </main>;
}
