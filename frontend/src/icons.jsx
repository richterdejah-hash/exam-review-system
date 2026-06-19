import React from "react";

function IconBase({ size = 24, children, ...props }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      {...props}
    >
      {children}
    </svg>
  );
}

export function ArrowRight(props) {
  return <IconBase {...props}><path d="M5 12h14" /><path d="m13 6 6 6-6 6" /></IconBase>;
}

export function Bell(props) {
  return <IconBase {...props}><path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9" /><path d="M10 21h4" /></IconBase>;
}

export function BookOpen(props) {
  return <IconBase {...props}><path d="M12 7v14" /><path d="M4 5h5a3 3 0 0 1 3 3v13a3 3 0 0 0-3-3H4z" /><path d="M20 5h-5a3 3 0 0 0-3 3v13a3 3 0 0 1 3-3h5z" /></IconBase>;
}

export function Bot(props) {
  return <IconBase {...props}><rect x="4" y="8" width="16" height="11" rx="2" /><path d="M12 8V4" /><path d="M9 13h.01" /><path d="M15 13h.01" /><path d="M8 17h8" /></IconBase>;
}

export function BriefcaseBusiness(props) {
  return <IconBase {...props}><rect x="3" y="7" width="18" height="13" rx="2" /><path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" /><path d="M3 13h18" /><path d="M12 12v2" /></IconBase>;
}

export function CalendarClock(props) {
  return <IconBase {...props}><path d="M8 2v4" /><path d="M16 2v4" /><rect x="3" y="4" width="18" height="17" rx="2" /><path d="M3 10h18" /><circle cx="12" cy="15" r="3" /><path d="M12 14v2l1.5 1" /></IconBase>;
}

export function CalendarDays(props) {
  return <IconBase {...props}><path d="M8 2v4" /><path d="M16 2v4" /><rect x="3" y="4" width="18" height="17" rx="2" /><path d="M3 10h18" /><path d="M8 14h.01" /><path d="M12 14h.01" /><path d="M16 14h.01" /><path d="M8 18h.01" /><path d="M12 18h.01" /></IconBase>;
}

export function ChartNoAxesCombined(props) {
  return <IconBase {...props}><path d="M4 19V5" /><path d="M8 19v-6" /><path d="M12 19v-9" /><path d="M16 19v-4" /><path d="M20 19V8" /><path d="m4 13 5-5 4 4 7-7" /></IconBase>;
}

export function CheckCircle2(props) {
  return <IconBase {...props}><circle cx="12" cy="12" r="9" /><path d="m8 12 3 3 5-6" /></IconBase>;
}

export function ChevronRight(props) {
  return <IconBase {...props}><path d="m9 18 6-6-6-6" /></IconBase>;
}

export function ClipboardList(props) {
  return <IconBase {...props}><rect x="5" y="4" width="14" height="17" rx="2" /><path d="M9 4a3 3 0 0 1 6 0" /><path d="M9 12h6" /><path d="M9 16h6" /></IconBase>;
}

export function Database(props) {
  return <IconBase {...props}><ellipse cx="12" cy="5" rx="8" ry="3" /><path d="M4 5v14c0 1.7 3.6 3 8 3s8-1.3 8-3V5" /><path d="M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3" /></IconBase>;
}

export function FilePenLine(props) {
  return <IconBase {...props}><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" /><path d="M14 2v6h6" /><path d="M9 15h3" /><path d="m14 18 5-5 2 2-5 5-3 1z" /></IconBase>;
}

export function FileText(props) {
  return <IconBase {...props}><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" /><path d="M14 2v6h6" /><path d="M8 13h8" /><path d="M8 17h6" /></IconBase>;
}

export function Gauge(props) {
  return <IconBase {...props}><path d="M4 19a9 9 0 1 1 16 0" /><path d="m12 14 4-4" /><path d="M12 14h.01" /></IconBase>;
}

export function GraduationCap(props) {
  return <IconBase {...props}><path d="m3 8 9-5 9 5-9 5z" /><path d="M7 11v4c0 2 2 4 5 4s5-2 5-4v-4" /><path d="M21 8v7" /></IconBase>;
}

export function Home(props) {
  return <IconBase {...props}><path d="m3 11 9-8 9 8" /><path d="M5 10v10h14V10" /><path d="M10 20v-6h4v6" /></IconBase>;
}

export function Library(props) {
  return <IconBase {...props}><path d="M4 19V5" /><path d="M8 19V5" /><path d="M12 19V5" /><path d="m16 6 4 13" /></IconBase>;
}

export function LogOut(props) {
  return <IconBase {...props}><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" /><path d="M16 17l5-5-5-5" /><path d="M21 12H9" /></IconBase>;
}

export function Mic(props) {
  return <IconBase {...props}><rect x="9" y="2" width="6" height="12" rx="3" /><path d="M5 10v2a7 7 0 0 0 14 0v-2" /><path d="M12 19v3" /></IconBase>;
}

export function PlayCircle(props) {
  return <IconBase {...props}><circle cx="12" cy="12" r="9" /><path d="m10 8 6 4-6 4z" /></IconBase>;
}

export function RefreshCw(props) {
  return <IconBase {...props}><path d="M21 12a9 9 0 0 1-15 6.7" /><path d="M3 12a9 9 0 0 1 15-6.7" /><path d="M18 3v5h-5" /><path d="M6 21v-5h5" /></IconBase>;
}

export function Search(props) {
  return <IconBase {...props}><circle cx="11" cy="11" r="7" /><path d="m20 20-3.5-3.5" /></IconBase>;
}

export function ShieldCheck(props) {
  return <IconBase {...props}><path d="M12 22s8-3 8-10V5l-8-3-8 3v7c0 7 8 10 8 10" /><path d="m9 12 2 2 4-5" /></IconBase>;
}

export function Target(props) {
  return <IconBase {...props}><circle cx="12" cy="12" r="9" /><circle cx="12" cy="12" r="5" /><circle cx="12" cy="12" r="1" /></IconBase>;
}

export function Timer(props) {
  return <IconBase {...props}><path d="M10 2h4" /><circle cx="12" cy="14" r="8" /><path d="M12 14l3-3" /></IconBase>;
}

export function Trophy(props) {
  return <IconBase {...props}><path d="M7 4h10v5a5 5 0 0 1-10 0z" /><path d="M7 6H4a2 2 0 0 0 0 4h3" /><path d="M17 6h3a2 2 0 0 1 0 4h-3" /><path d="M12 14v4" /><path d="M8 22h8" /></IconBase>;
}

export function UserRound(props) {
  return <IconBase {...props}><circle cx="12" cy="8" r="4" /><path d="M4 21a8 8 0 0 1 16 0" /></IconBase>;
}
