import { ArrowRight, CheckCircle2, FileText, RefreshCw, ShieldCheck } from "lucide-react";
import { Link } from "react-router-dom";
import { BrandLogo } from "../components/BrandLogo";

export function LandingPage() {
  return (
    <div className="min-h-screen bg-[#FAF9F6] text-slate-900 flex flex-col">
      <header className="border-b border-stone-200/80 bg-white/80 backdrop-blur-sm sticky top-0 z-10">
        <div className="max-w-6xl mx-auto px-6 py-4 flex items-center justify-between">
          <BrandLogo />
          <div className="flex items-center gap-3">
            <Link
              to="/login"
              className="px-4 py-2 text-sm font-medium text-slate-600 hover:text-slate-900 transition-colors"
            >
              Sign in
            </Link>
            <Link
              to="/register"
              className="px-4 py-2 text-sm font-medium bg-slate-900 text-white rounded-lg hover:bg-slate-800 transition-colors shadow-sm"
            >
              Get started
            </Link>
          </div>
        </div>
      </header>

      <main className="flex-1 max-w-6xl mx-auto px-6 py-16 md:py-24 w-full">
        <div className="max-w-3xl">
          <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-emerald-50 border border-emerald-200/70 text-emerald-800 text-xs font-medium mb-6">
            <span className="h-1.5 w-1.5 rounded-full bg-emerald-600" />
            Personal Ownership & Post-Purchase Vault
          </span>
          <h1 className="text-4xl md:text-5xl font-bold tracking-tight text-slate-900 leading-[1.15] mb-6">
            You buy the product.
            <br />
            <span className="text-slate-500">We take care of everything that comes after.</span>
          </h1>
          <p className="text-lg text-slate-600 mb-9 leading-relaxed max-w-2xl">
            Keep every invoice, return window, warranty, refund check, and maintenance schedule in
            one calm, organized place—without digging through old emails.
          </p>
          <div className="flex flex-wrap gap-3">
            <Link
              to="/register"
              className="inline-flex items-center gap-2 px-6 py-3 bg-slate-900 text-white text-sm font-medium rounded-xl hover:bg-slate-800 transition-colors shadow-sm"
            >
              Create free account
              <ArrowRight className="h-4 w-4 text-emerald-400" />
            </Link>
            <Link
              to="/login"
              className="inline-flex items-center gap-2 px-6 py-3 bg-white border border-stone-200 text-slate-700 text-sm font-medium rounded-xl hover:bg-stone-50 transition-colors"
            >
              Sign in
            </Link>
          </div>
        </div>

        <div className="grid md:grid-cols-3 gap-6 mt-20">
          <div className="p-6 rounded-2xl border border-stone-200/80 bg-white shadow-[0_1px_2px_rgba(0,0,0,0.03)]">
            <div className="h-10 w-10 rounded-xl bg-stone-100 flex items-center justify-center mb-4">
              <FileText className="h-5 w-5 text-slate-800" />
            </div>
            <h2 className="font-semibold text-base text-slate-900 mb-2">
              1. Store Invoices & Receipts
            </h2>
            <p className="text-sm text-slate-600 leading-relaxed">
              Upload PDFs or receipt photos. Order details are extracted automatically, duplicates
              are flagged, and your originals stay downloadable anytime.
            </p>
          </div>

          <div className="p-6 rounded-2xl border border-stone-200/80 bg-white shadow-[0_1px_2px_rgba(0,0,0,0.03)]">
            <div className="h-10 w-10 rounded-xl bg-emerald-50 flex items-center justify-center mb-4">
              <ShieldCheck className="h-5 w-5 text-emerald-700" />
            </div>
            <h2 className="font-semibold text-base text-slate-900 mb-2">
              2. Never Miss a Window
            </h2>
            <p className="text-sm text-slate-600 leading-relaxed">
              Check return eligibility against verified merchant rules, get 30-day warranty expiry
              reminders, and track appliance maintenance.
            </p>
          </div>

          <div className="p-6 rounded-2xl border border-stone-200/80 bg-white shadow-[0_1px_2px_rgba(0,0,0,0.03)]">
            <div className="h-10 w-10 rounded-xl bg-stone-100 flex items-center justify-center mb-4">
              <RefreshCw className="h-5 w-5 text-slate-800" />
            </div>
            <h2 className="font-semibold text-base text-slate-900 mb-2">
              3. Verify Every Refund
            </h2>
            <p className="text-sm text-slate-600 leading-relaxed">
              Match expected merchant refunds against imported bank CSV statements so you know
              immediately if a credit never arrived.
            </p>
          </div>
        </div>

        <div className="mt-12 p-5 rounded-2xl border border-stone-200/80 bg-white/70 flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <CheckCircle2 className="h-5 w-5 text-emerald-600 shrink-0" />
            <p className="text-sm text-slate-600">
              <span className="font-medium text-slate-900">Privacy by design:</span> We never ask
              for bank passwords or card numbers, and your data is exportable as JSON anytime.
            </p>
          </div>
        </div>
      </main>
    </div>
  );
}
