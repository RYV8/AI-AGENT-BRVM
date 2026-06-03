import { redirect } from "next/navigation";

type PageProps = {
  params: {
    ticker: string;
  };
};

export default function LegacyTickerPage({ params }: PageProps) {
  redirect("/app/entreprise/" + encodeURIComponent(params.ticker.toUpperCase()));
}
