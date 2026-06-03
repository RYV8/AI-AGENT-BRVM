import type { ButtonHTMLAttributes, MouseEventHandler, ReactNode } from "react";

import Link from "next/link";

import { Button, type ButtonProps } from "@/components/ui/button";
import { cn } from "@/lib/utils";

type Tone = "light" | "dark";
type Intent = "primary" | "secondary" | "ghost";

const VARIANT_MAP: Record<Tone, Record<Intent, ButtonProps["variant"]>> = {
  dark: {
    primary: "hero",
    secondary: "heroOutline",
    ghost: "heroOutline",
  },
  light: {
    primary: "default",
    secondary: "outline",
    ghost: "ghost",
  },
};

type CTAProps = {
  tone?: Tone;
  intent?: Intent;
  size?: ButtonProps["size"];
  className?: string;
  children: ReactNode;
  to?: string;
  href?: string;
  onClick?: MouseEventHandler<HTMLButtonElement>;
  type?: ButtonHTMLAttributes<HTMLButtonElement>["type"];
  disabled?: boolean;
};

export function CTA({
  tone = "light",
  intent = "primary",
  size,
  className,
  children,
  to,
  href,
  onClick,
  type,
  disabled,
}: CTAProps) {
  const variant = VARIANT_MAP[tone][intent];

  if (to) {
    return (
      <Button asChild variant={variant} size={size} className={cn(className)}>
        <Link href={to}>{children}</Link>
      </Button>
    );
  }

  if (href) {
    return (
      <Button asChild variant={variant} size={size} className={cn(className)}>
        <a href={href} target="_blank" rel="noopener noreferrer">
          {children}
        </a>
      </Button>
    );
  }

  return (
    <Button
      variant={variant}
      size={size}
      className={cn(className)}
      onClick={onClick}
      type={type}
      disabled={disabled}
    >
      {children}
    </Button>
  );
}
