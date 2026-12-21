import type { ReactNode } from "react";

interface EvidenceCardProps {
  index: number;
  title: string;
  tone?: "green" | "amber" | "red" | "blue";
  children: ReactNode;
}

export function EvidenceCard({
  index,
  title,
  tone = "green",
  children,
}: EvidenceCardProps) {
  return (
    <section className={`evidence-card evidence-${tone}`}>
      <header>
        <span className="evidence-index">{index}</span>
        <h3>{title}</h3>
      </header>
      <div className="evidence-body">{children}</div>
    </section>
  );
}
