export interface CountryFXConfig {
  country_code: string;
  country_name: string;
  flag_code: string;
  currency_code: string;
  currency_symbol: string;
  decimal_places: number;
  default_locale: string;
  exchange_rate: string | number;
  base_fee_usd?: string | number;
  per_kg_fee_usd?: string | number;
  customs_rate_pct?: string | number;
  estimated_days_min: number;
  estimated_days_max: number;
  local_hub_name: string;
  local_hub_address?: string | null;
  local_support_whatsapp?: string | null;
  payment_methods: Array<{
    code?: string;
    type?: string;
    label?: string;
    label_fr?: string | null;
    label_vi?: string | null;
    instructions?: string | null;
  }>;
}

export const FALLBACK_COUNTRIES: CountryFXConfig[] = [
  {
    country_code: "KE",
    country_name: "Kenya",
    flag_code: "KE",
    currency_code: "KES",
    currency_symbol: "KES",
    decimal_places: 0,
    default_locale: "en",
    exchange_rate: "133.90",
    estimated_days_min: 5,
    estimated_days_max: 8,
    local_hub_name: "Nairobi Collection Hub",
    local_hub_address: "Cherubim Express Desk, Nairobi CBD, Kenya",
    payment_methods: [
      { code: "MPESA", label: "M-Pesa STK Push" },
      { code: "BANK_TRANSFER", label: "Equity Bank Paybill (247247)" },
    ],
  },
  {
    country_code: "CM",
    country_name: "Cameroon",
    flag_code: "CM",
    currency_code: "XAF",
    currency_symbol: "FCFA",
    decimal_places: 0,
    default_locale: "fr",
    exchange_rate: "628.30",
    estimated_days_min: 6,
    estimated_days_max: 10,
    local_hub_name: "Douala / Yaoundé Agency",
    local_hub_address: "Akwa Express Counter, Douala, Cameroon",
    payment_methods: [
      { code: "MOBILE_MONEY", label: "MTN MoMo / Orange Money Cameroon" },
      { code: "BANK_TRANSFER", label: "Bank Transfer (XAF)" },
    ],
  },
  {
    country_code: "GH",
    country_name: "Ghana",
    flag_code: "GH",
    currency_code: "GHS",
    currency_symbol: "GH₵",
    decimal_places: 2,
    default_locale: "en",
    exchange_rate: "16.27",
    estimated_days_min: 6,
    estimated_days_max: 9,
    local_hub_name: "Accra Osu Dispatch Hub",
    local_hub_address: "Osu Oxford Street Counter, Accra, Ghana",
    payment_methods: [
      { code: "MOBILE_MONEY", label: "MTN Mobile Money / Telecel Cash" },
      { code: "BANK_TRANSFER", label: "Bank Transfer (GHS)" },
    ],
  },
  {
    country_code: "CI",
    country_name: "Ivory Coast",
    flag_code: "CI",
    currency_code: "XOF",
    currency_symbol: "CFA",
    decimal_places: 0,
    default_locale: "fr",
    exchange_rate: "628.30",
    estimated_days_min: 6,
    estimated_days_max: 10,
    local_hub_name: "Abidjan Plateau Hub",
    local_hub_address: "Plateau Dispatch Point, Abidjan, Côte d'Ivoire",
    payment_methods: [
      { code: "MOBILE_MONEY", label: "Orange Money / Wave / MTN MoMo CI" },
      { code: "BANK_TRANSFER", label: "Virement Bancaire (XOF)" },
    ],
  },
  {
    country_code: "GN",
    country_name: "Guinea",
    flag_code: "GN",
    currency_code: "GNF",
    currency_symbol: "GNF",
    decimal_places: 0,
    default_locale: "fr",
    exchange_rate: "8858.00",
    estimated_days_min: 7,
    estimated_days_max: 11,
    local_hub_name: "Conakry Kaloum Desk",
    local_hub_address: "Kaloum Express Hub, Conakry, Guinea",
    payment_methods: [
      { code: "MOBILE_MONEY", label: "Orange Money / MTN Areeba Guinea" },
      { code: "BANK_TRANSFER", label: "Virement Bancaire (GNF)" },
    ],
  },
  {
    country_code: "SN",
    country_name: "Senegal",
    flag_code: "SN",
    currency_code: "XOF",
    currency_symbol: "CFA",
    decimal_places: 0,
    default_locale: "fr",
    exchange_rate: "628.30",
    estimated_days_min: 6,
    estimated_days_max: 10,
    local_hub_name: "Dakar Point E Agency",
    local_hub_address: "Point E Logistics Desk, Dakar, Senegal",
    payment_methods: [
      { code: "MOBILE_MONEY", label: "Wave / Orange Money Senegal" },
      { code: "BANK_TRANSFER", label: "Virement Bancaire (XOF)" },
    ],
  },
  {
    country_code: "ZA",
    country_name: "South Africa",
    flag_code: "ZA",
    currency_code: "ZAR",
    currency_symbol: "R",
    decimal_places: 2,
    default_locale: "en",
    exchange_rate: "18.65",
    estimated_days_min: 5,
    estimated_days_max: 8,
    local_hub_name: "Johannesburg Sandton Hub",
    local_hub_address: "Sandton Express Counter, Johannesburg, South Africa",
    payment_methods: [
      { code: "BANK_TRANSFER", label: "Instant EFT / Bank Transfer (ZAR)" },
    ],
  },
  {
    country_code: "GA",
    country_name: "Gabon",
    flag_code: "GA",
    currency_code: "XAF",
    currency_symbol: "FCFA",
    decimal_places: 0,
    default_locale: "fr",
    exchange_rate: "628.30",
    estimated_days_min: 7,
    estimated_days_max: 11,
    local_hub_name: "Libreville Glass Agency",
    local_hub_address: "Quartier Glass Counter, Libreville, Gabon",
    payment_methods: [
      { code: "MOBILE_MONEY", label: "Airtel Money / Moov Money Gabon" },
      { code: "BANK_TRANSFER", label: "Virement Bancaire (XAF)" },
    ],
  },
  {
    country_code: "CG",
    country_name: "Congo Brazzaville",
    flag_code: "CG",
    currency_code: "XAF",
    currency_symbol: "FCFA",
    decimal_places: 0,
    default_locale: "fr",
    exchange_rate: "628.30",
    estimated_days_min: 7,
    estimated_days_max: 11,
    local_hub_name: "Brazzaville / Pointe-Noire Hub",
    local_hub_address: "Centre-Ville Agency, Brazzaville, Republic of Congo",
    payment_methods: [
      { code: "MOBILE_MONEY", label: "MTN Mobile Money / Airtel Money Congo" },
      { code: "BANK_TRANSFER", label: "Virement Bancaire (XAF)" },
    ],
  },
  {
    country_code: "CD",
    country_name: "Congo Kinshasa",
    flag_code: "CD",
    currency_code: "USD",
    currency_symbol: "USD",
    decimal_places: 2,
    default_locale: "fr",
    exchange_rate: "1.02",
    estimated_days_min: 7,
    estimated_days_max: 12,
    local_hub_name: "Kinshasa Gombe Hub",
    local_hub_address: "Gombe Air Freight Counter, Kinshasa, DR Congo",
    payment_methods: [
      { code: "MOBILE_MONEY", label: "M-Pesa DRC / Airtel / Orange Money Kinshasa" },
      { code: "BANK_TRANSFER", label: "Rawbank / Equity BCDC USD Transfer" },
    ],
  },
];

export function formatUsd(amountUsd: string | number): string {
  const n = Number(amountUsd);
  if (!Number.isFinite(n)) return "$0.00";
  return `$${n.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

export function formatLocalFromUsd(
  amountUsd: string | number,
  country: CountryFXConfig,
  overrideLocalAmount?: string | number | null,
  locale = "en-US",
): string {
  const numericOverride =
    overrideLocalAmount !== null && overrideLocalAmount !== undefined ? Number(overrideLocalAmount) : NaN;
  const val = Number.isFinite(numericOverride)
    ? numericOverride
    : Number(amountUsd) * Number(country.exchange_rate || 1);
  if (!Number.isFinite(val)) return `${country.currency_symbol} 0`;

  const decimals = Math.max(0, Math.min(2, country.decimal_places ?? 0));
  const formatted = val.toLocaleString(locale, {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  });

  if (country.currency_symbol === "FCFA" || country.currency_symbol === "CFA") {
    return `${formatted} ${country.currency_symbol}`;
  }
  return `${country.currency_symbol} ${formatted}`;
}
