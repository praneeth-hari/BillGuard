interface ReportHeaderProps {
  title: string;
  subtitle?: string | null;
  checkedDate?: string | null;
  itemsCount?: number | null;
}

export function ReportHeader({
  title,
  subtitle,
  checkedDate,
  itemsCount,
}: ReportHeaderProps) {
  return (
    <header className="report-header">
      <div className="report-header-left">
        <h1>{title}</h1>
        {subtitle && <p className="report-header-sub">{subtitle}</p>}
      </div>
      {(checkedDate || itemsCount !== undefined && itemsCount !== null) && (
        <div className="report-header-right">
          {checkedDate && <div>Checked {checkedDate}</div>}
          {itemsCount !== undefined && itemsCount !== null && (
            <div>
              {itemsCount} {itemsCount === 1 ? "item" : "items"} read
            </div>
          )}
        </div>
      )}
    </header>
  );
}
