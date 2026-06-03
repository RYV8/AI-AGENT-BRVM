"use client";

import { useId } from "react";

import { Area, AreaChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import type { PriceChartPoint } from "@/lib/brvm-data";
import { formatFCFA } from "@/lib/format";

interface PriceChartProps {
  data: PriceChartPoint[];
  color?: string;
  height?: number;
}

export function PriceChart({ data, color = "var(--primary)", height = 220 }: PriceChartProps) {
  const gradientId = useId().replace(/:/g, "");

  if (data.length === 0) {
    return (
      <div className="flex h-[220px] items-center justify-center rounded-lg border border-dashed text-sm text-muted-foreground">
        Aucun historique de prix disponible.
      </div>
    );
  }

  return (
    <ResponsiveContainer width="100%" height={height}>
      <AreaChart data={data} margin={{ top: 5, right: 5, left: -10, bottom: 0 }}>
        <defs>
          <linearGradient id={gradientId} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={color} stopOpacity={0.35} />
            <stop offset="100%" stopColor={color} stopOpacity={0} />
          </linearGradient>
        </defs>
        <XAxis
          dataKey="date"
          tick={{ fontSize: 10, fill: "var(--muted-foreground)" }}
          tickLine={false}
          axisLine={false}
          minTickGap={24}
        />
        <YAxis tick={{ fontSize: 10, fill: "var(--muted-foreground)" }} tickLine={false} axisLine={false} width={58} />
        <Tooltip
          contentStyle={{
            fontSize: 12,
            background: "var(--card)",
            border: "1px solid var(--border)",
            borderRadius: 8,
          }}
          formatter={(value: number) => [formatFCFA(value), "Cours"]}
        />
        <Area type="monotone" dataKey="price" stroke={color} fill={`url(#${gradientId})`} strokeWidth={2} />
      </AreaChart>
    </ResponsiveContainer>
  );
}
