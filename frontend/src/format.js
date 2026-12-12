export const money = (v, digits = 0) => {
  const a = Math.abs(v);
  const sign = v < 0 ? "−" : "";
  if (a >= 1e6) return `${sign}$${(a / 1e6).toFixed(2)}M`;
  if (a >= 1e3) return `${sign}$${(a / 1e3).toFixed(digits)}K`;
  return `${sign}$${a.toFixed(0)}`;
};
export const pct = (v, digits = 0) => `${(v * 100).toFixed(digits)}%`;
export const num = (v) => v.toLocaleString("en-US");
