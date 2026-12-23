export function BrandLogo({ size = "md" }: { size?: "sm" | "md" }) {
  const dim = size === "sm" ? "h-7 w-7" : "h-8 w-8";
  return (
    <div className="inline-flex items-center gap-2.5 select-none">
      <div
        className={`${dim} rounded-xl bg-slate-900 text-white flex items-center justify-center shadow-sm`}
      >
        <svg
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
          className="w-4 h-4 text-emerald-400"
        >
          <path d="M6 2h12v20l-3-2-3 2-3-2-3 2V2z" />
          <path d="m9 11 2 2 4-4" />
        </svg>
      </div>
      <span className="font-semibold text-base tracking-tight text-slate-900">AfterBuy</span>
    </div>
  );
}
