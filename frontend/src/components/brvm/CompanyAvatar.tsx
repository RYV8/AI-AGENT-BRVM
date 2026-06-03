interface CompanyAvatarProps {
  ticker: string;
  color: string;
  size?: "sm" | "md" | "lg";
}

export function CompanyAvatar({ ticker, color, size = "md" }: CompanyAvatarProps) {
  const dimensions =
    size === "sm"
      ? "h-8 w-8 text-xs"
      : size === "lg"
        ? "h-14 w-14 text-base"
        : "h-10 w-10 text-sm";

  return (
    <div
      className={`flex ${dimensions} shrink-0 items-center justify-center rounded-md font-display font-semibold text-white shadow-sm`}
      style={{ backgroundColor: color }}
      aria-hidden
    >
      {ticker.slice(0, 2).toUpperCase()}
    </div>
  );
}
