type HealthBadgeProps = {
  status: "checking" | "online" | "offline";
  message?: string;
};

export function HealthBadge({ status, message }: HealthBadgeProps) {
  const label =
    status === "checking"
      ? "Checking backend"
      : status === "online"
        ? "Backend online"
        : "Backend offline";

  return (
    <div className={`health-badge health-badge--${status}`}>
      <span className="health-badge__dot" aria-hidden="true" />
      <span>{label}</span>
      {message ? <span className="health-badge__message">{message}</span> : null}
    </div>
  );
}
