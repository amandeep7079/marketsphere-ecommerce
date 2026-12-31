import React from "react";

export default function BrandLogo({ siteName = "MarketSphere", tagline = "", size = "md" }) {
  const splitIdx = siteName.toLowerCase().indexOf("sphere");
  const firstPart = splitIdx > 0 ? siteName.slice(0, splitIdx) : siteName;
  const secondPart = splitIdx > 0 ? siteName.slice(splitIdx) : "";

  const iconSize = size === "sm" ? "w-8 h-8" : "w-10 h-10";
  const textSize = size === "sm" ? "text-base" : "text-lg md:text-xl";

  return (
    <div className="inline-flex items-center gap-2.5 select-none">
      <svg
        xmlns="http://www.w3.org/2000/svg"
        viewBox="0 0 64 64"
        fill="none"
        className={`${iconSize} shrink-0 drop-shadow-sm transition-transform group-hover:scale-105`}
      >
        <defs>
          <linearGradient id="ms-bg" x1="0" y1="0" x2="64" y2="64" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#2563eb" />
            <stop offset="100%" stopColor="#1e3a8a" />
          </linearGradient>
          <linearGradient id="ms-gold" x1="16" y1="16" x2="48" y2="52" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#fcd34d" />
            <stop offset="100%" stopColor="#f59e0b" />
          </linearGradient>
        </defs>
        <rect width="64" height="64" rx="16" fill="url(#ms-bg)" stroke="#60a5fa" strokeOpacity="0.35" strokeWidth="2" />
        <path d="M22 24C22 18.477 26.477 14 32 14C37.523 14 42 18.477 42 24" stroke="#ffffff" strokeWidth="4" strokeLinecap="round" />
        <rect x="15" y="24" width="34" height="26" rx="7" fill="url(#ms-gold)" />
        <path d="M24 36L29.5 41.5L40.5 30.5" stroke="#0f172a" strokeWidth="4" strokeLinecap="round" strokeLinejoin="round" />
      </svg>

      <div>
        <div className={`${textSize} font-extrabold tracking-tight leading-none text-white`}>
          <span>{firstPart}</span>
          {secondPart && <span className="text-amber-400">{secondPart}</span>}
        </div>
        {tagline && (
          <div className="text-[10px] text-blue-200 font-medium tracking-wider uppercase mt-0.5 hidden sm:block">
            {tagline}
          </div>
        )}
      </div>
    </div>
  );
}
