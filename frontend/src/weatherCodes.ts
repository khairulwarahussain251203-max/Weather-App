/** WMO weather interpretation (Open-Meteo). https://open-meteo.com/en/docs */
export function wmoIcon(code: number | null | undefined): string {
  if (code == null) return "❔";
  if (code === 0) return "☀️";
  if (code <= 3) return "⛅";
  if (code <= 48) return "🌫️";
  if (code <= 57) return "🌧️";
  if (code <= 67) return "🌧️";
  if (code <= 77) return "❄️";
  if (code <= 82) return "🌧️";
  if (code <= 86) return "❄️";
  if (code <= 99) return "⛈️";
  return "🌡️";
}

export function travelTips(
  code: number | null | undefined,
  windKmh: number | null | undefined,
  precipProb: number | null | undefined
): string[] {
  const tips: string[] = [];
  if (code != null && code >= 51) tips.push("Pack a compact umbrella or rain shell.");
  if (code != null && code >= 71 && code <= 86) tips.push("Icy surfaces possible—plan extra commute time.");
  if (windKmh != null && windKmh > 40) tips.push("Strong wind: secure loose items; cyclists should take care on bridges.");
  if (precipProb != null && precipProb >= 60) tips.push("High chance of precipitation—waterproof footwear helps.");
  if (tips.length === 0) tips.push("Conditions look mild—still check hourly updates before travel.");
  tips.push(
    "Less obvious: UV can be high on cool days; air dryness indoors may affect comfort on long flights."
  );
  return tips;
}
