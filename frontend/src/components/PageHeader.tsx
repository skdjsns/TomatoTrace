import type { ReactNode } from "react";


interface PageHeaderProps {
  title: string;
  context?: string;
  description?: string;
  actions?: ReactNode;
}


export function PageHeader({
  title,
  context,
  description,
  actions,
}: PageHeaderProps) {
  return (
    <header className="page-heading">
      <div className="page-heading-copy">
        {context && <span className="page-context">{context}</span>}
        <h1>{title}</h1>
        {description && <p>{description}</p>}
      </div>
      {actions && <div className="page-heading-actions">{actions}</div>}
    </header>
  );
}
