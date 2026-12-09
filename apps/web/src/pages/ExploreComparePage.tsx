import React, { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { apiFetch } from "../api/client";
import { useAuth } from "../context/AuthContext";

interface DestinationItem {
  id: string;
  name: string;
  country_code: string;
  iana_timezone: string;
  latitude: string;
  longitude: string;
  climate_summary: string;
  source_attribution: string;
}

interface POIItem {
  id: string;
  name: string;
  category: string;
  wheelchair_accessible: boolean;
  attribution: string;
  distance_km: number | null;
}

interface WeatherItem {
  id: string;
  target_month: number;
  temp_min_c: string;
  temp_max_c: string;
  precipitation_mm: string;
  summary: string;
  source_attribution: string;
  disclaimer: string;
}

interface OfferQuoteItem {
  id: string;
  provider_name: string;
  vertical: string;
  source_mode: string;
  external_offer_ref: string;
  title: string;
  origin_code: string;
  destination_code: string;
  duration_minutes: number;
  iana_timezone: string;
  unit_price: string;
  taxes_and_fees: string;
  total_price: string;
  currency: string;
  cancellation_policy: string;
}

interface CompareResponse {
  currency: string;
  cheapest_offer_id: string;
  shortest_duration_offer_id: string;
  price_spread: string;
  offers: OfferQuoteItem[];
}

const inputStyle: React.CSSProperties = {
  width: "100%",
  padding: "0.55rem 0.7rem",
  borderRadius: "6px",
  border: "1px solid var(--border)",
  background: "var(--bg)",
  color: "var(--text)",
  marginTop: "0.25rem",
};

export function ExploreComparePage() {
  const { user } = useAuth();
  const navigate = useNavigate();

  const [destinations, setDestinations] = useState<DestinationItem[]>([]);
  const [selectedDestId, setSelectedDestId] = useState<string>("");
  const [categoryFilter, setCategoryFilter] = useState<string>("");
  const [radiusKm, setRadiusKm] = useState<string>("5");
  const [wheelchairOnly, setWheelchairOnly] = useState<boolean>(false);
  const [pois, setPois] = useState<POIItem[]>([]);
  const [poiAttribution, setPoiAttribution] = useState<string>("© OpenStreetMap contributors");
  const [weather, setWeather] = useState<WeatherItem[]>([]);
  const [weatherAttribution, setWeatherAttribution] = useState<string>("Open-Meteo.com (CC BY 4.0)");

  const [vertical, setVertical] = useState<string>("RAIL");
  const [origin, setOrigin] = useState<string>("KANDY");
  const [offerDest, setOfferDest] = useState<string>("ELLA");
  const [startDate, setStartDate] = useState<string>("2027-01-12");
  const [endDate, setEndDate] = useState<string>("2027-01-14");
  const [partySize, setPartySize] = useState<number>(2);
  const [currency, setCurrency] = useState<string>("LKR");
  const [offers, setOffers] = useState<OfferQuoteItem[]>([]);
  const [offerDisclaimer, setOfferDisclaimer] = useState<string>("");
  const [selectedOfferIds, setSelectedOfferIds] = useState<string[]>([]);
  const [compareResult, setCompareResult] = useState<CompareResponse | null>(null);
  const [loadingOffers, setLoadingOffers] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!user) {
      navigate("/login");
      return;
    }
    apiFetch<DestinationItem[]>("/api/v1/destinations/")
      .then((list) => {
        setDestinations(list);
        if (list.length > 0) {
          setSelectedDestId(list[0].id);
        }
      })
      .catch((err: Error) => setError(err.message));
  }, [user, navigate]);

  const loadDestinationDetails = useCallback(async () => {
    if (!selectedDestId) return;
    setError(null);
    try {
      const params = new URLSearchParams();
      if (categoryFilter) params.set("category", categoryFilter);
      if (radiusKm) params.set("radius_km", radiusKm);
      if (wheelchairOnly) params.set("wheelchair_accessible", "true");

      const poiRes = await apiFetch<{ attribution: string; results: POIItem[] }>(
        `/api/v1/destinations/${selectedDestId}/pois/?${params.toString()}`
      );
      setPois(poiRes.results);
      setPoiAttribution(poiRes.attribution);

      const weatherRes = await apiFetch<{ source_attribution: string; results: WeatherItem[] }>(
        `/api/v1/destinations/${selectedDestId}/weather/`
      );
      setWeather(weatherRes.results);
      setWeatherAttribution(weatherRes.source_attribution);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load destination insights.");
    }
  }, [selectedDestId, categoryFilter, radiusKm, wheelchairOnly]);

  useEffect(() => {
    loadDestinationDetails();
  }, [loadDestinationDetails]);

  const searchOffers = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setCompareResult(null);
    setSelectedOfferIds([]);
    setLoadingOffers(true);
    try {
      const payload: Record<string, unknown> = {
        origin,
        destination: offerDest,
        start_date: startDate,
        end_date: endDate,
        party_size: Number(partySize),
        currency,
      };
      if (vertical) payload.vertical = vertical;

      const res = await apiFetch<{ disclaimer: string; results: OfferQuoteItem[] }>("/api/v1/offers/search/", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      setOffers(res.results);
      setOfferDisclaimer(res.disclaimer);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Offer search failed.");
    } finally {
      setLoadingOffers(false);
    }
  };

  const toggleOfferSelection = (offerId: string) => {
    setSelectedOfferIds((prev) =>
      prev.includes(offerId) ? prev.filter((id) => id !== offerId) : prev.length < 5 ? [...prev, offerId] : prev
    );
  };

  const runComparison = async () => {
    if (selectedOfferIds.length < 2) return;
    setError(null);
    try {
      const res = await apiFetch<CompareResponse>("/api/v1/offers/compare/", {
        method: "POST",
        body: JSON.stringify({ offer_ids: selectedOfferIds }),
      });
      setCompareResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Offer comparison failed.");
    }
  };

  const activeDestination = destinations.find((d) => d.id === selectedDestId);

  return (
    <div style={{ display: "grid", gap: "1.75rem" }}>
      {error && (
        <p role="alert" style={{ color: "var(--warn)", background: "rgba(245,158,11,0.12)", padding: "0.75rem", borderRadius: "8px", margin: 0 }}>
          {error}
        </p>
      )}

      <section aria-labelledby="dest-heading" style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "12px", padding: "1.5rem" }}>
        <h1 id="dest-heading" style={{ marginTop: 0 }}>Explore Destinations, PostGIS POIs &amp; Climate (M03)</h1>

        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: "0.85rem", marginBottom: "1rem" }}>
          <label>
            Destination
            <select value={selectedDestId} onChange={(e) => setSelectedDestId(e.target.value)} style={inputStyle}>
              {destinations.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.name} ({d.country_code}) — {d.iana_timezone}
                </option>
              ))}
            </select>
          </label>
          <label>
            POI Category
            <select value={categoryFilter} onChange={(e) => setCategoryFilter(e.target.value)} style={inputStyle}>
              <option value="">All Categories</option>
              <option value="ATTRACTION">ATTRACTION</option>
              <option value="RESTAURANT">RESTAURANT</option>
              <option value="SHOPPING">SHOPPING</option>
              <option value="STAY">STAY</option>
              <option value="TRANSPORT">TRANSPORT</option>
            </select>
          </label>
          <label>
            PostGIS Radius (km)
            <input type="number" min={1} max={50} value={radiusKm} onChange={(e) => setRadiusKm(e.target.value)} style={inputStyle} />
          </label>
          <label style={{ display: "flex", alignItems: "center", gap: "0.5rem", paddingTop: "1.4rem" }}>
            <input type="checkbox" checked={wheelchairOnly} onChange={(e) => setWheelchairOnly(e.target.checked)} />
            Wheelchair Accessible Only
          </label>
        </div>

        {activeDestination && (
          <p style={{ color: "var(--muted)", fontSize: "0.92rem", marginTop: 0 }}>
            {activeDestination.climate_summary}
          </p>
        )}

        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))", gap: "1rem", marginTop: "1rem" }}>
          <div>
            <h2 style={{ fontSize: "1.05rem", marginTop: 0 }}>Nearby POIs ({pois.length})</h2>
            <p style={{ fontSize: "0.8rem", color: "var(--muted)", marginTop: "-0.3rem" }}>Attribution: {poiAttribution}</p>
            <div style={{ display: "grid", gap: "0.6rem" }}>
              {pois.map((p) => (
                <div key={p.id} style={{ border: "1px solid var(--border)", borderRadius: "8px", padding: "0.75rem" }}>
                  <div style={{ display: "flex", justifyContent: "space-between", gap: "0.5rem" }}>
                    <strong>{p.name}</strong>
                    <span style={{ color: "var(--accent)", fontSize: "0.85rem" }}>
                      {p.distance_km !== null ? `${p.distance_km} km` : ""}
                    </span>
                  </div>
                  <div style={{ fontSize: "0.82rem", color: "var(--muted)", marginTop: "0.25rem" }}>
                    {p.category} • {p.wheelchair_accessible ? "Wheelchair Accessible" : "Standard Access"}
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div>
            <h2 style={{ fontSize: "1.05rem", marginTop: 0 }}>Seasonal Weather Guidance</h2>
            <p style={{ fontSize: "0.8rem", color: "var(--muted)", marginTop: "-0.3rem" }}>Source: {weatherAttribution}</p>
            <div style={{ display: "grid", gap: "0.6rem" }}>
              {weather.map((w) => (
                <div key={w.id} style={{ border: "1px solid var(--border)", borderRadius: "8px", padding: "0.75rem" }}>
                  <strong>Month {w.target_month}: {w.temp_min_c}°C – {w.temp_max_c}°C</strong>
                  <div style={{ fontSize: "0.85rem", marginTop: "0.2rem" }}>{w.summary}</div>
                  <div style={{ fontSize: "0.78rem", color: "var(--muted)", marginTop: "0.25rem" }}>
                    Avg Precip: {w.precipitation_mm} mm • {w.disclaimer}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      <section aria-labelledby="offers-heading" style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "12px", padding: "1.5rem" }}>
        <h2 id="offers-heading" style={{ marginTop: 0 }}>Multi-Vertical Offer Search &amp; Comparison (M04)</h2>

        <form onSubmit={searchOffers} style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(150px, 1fr))", gap: "0.75rem", marginBottom: "1.25rem" }}>
          <label>
            Vertical
            <select value={vertical} onChange={(e) => setVertical(e.target.value)} style={inputStyle}>
              <option value="">All 6 Verticals</option>
              <option value="FLIGHT">FLIGHT</option>
              <option value="HOTEL">HOTEL</option>
              <option value="RAIL">RAIL</option>
              <option value="BUS">BUS</option>
              <option value="CAR_RENTAL">CAR_RENTAL</option>
              <option value="EVENT">EVENT</option>
            </select>
          </label>
          <label>
            Origin
            <input type="text" value={origin} onChange={(e) => setOrigin(e.target.value)} style={inputStyle} placeholder="CMB or KANDY" />
          </label>
          <label>
            Destination
            <input type="text" required value={offerDest} onChange={(e) => setOfferDest(e.target.value)} style={inputStyle} placeholder="ELLA or NRT" />
          </label>
          <label>
            Start Date
            <input type="date" required value={startDate} onChange={(e) => setStartDate(e.target.value)} style={inputStyle} />
          </label>
          <label>
            End Date
            <input type="date" required value={endDate} onChange={(e) => setEndDate(e.target.value)} style={inputStyle} />
          </label>
          <label>
            Party Size
            <input type="number" min={1} max={20} required value={partySize} onChange={(e) => setPartySize(Number(e.target.value))} style={inputStyle} />
          </label>
          <label>
            Currency
            <input type="text" maxLength={3} required value={currency} onChange={(e) => setCurrency(e.target.value.toUpperCase())} style={inputStyle} />
          </label>
          <div style={{ display: "flex", alignItems: "flex-end" }}>
            <button type="submit" disabled={loadingOffers} style={{ width: "100%", padding: "0.6rem", borderRadius: "6px", border: "none", background: "var(--accent)", color: "#000", fontWeight: 700, cursor: "pointer" }}>
              {loadingOffers ? "Searching..." : "Search Offers"}
            </button>
          </div>
        </form>

        {offerDisclaimer && (
          <p style={{ fontSize: "0.82rem", color: "var(--warn)", marginTop: 0 }}>{offerDisclaimer}</p>
        )}

        {offers.length > 0 && (
          <div style={{ marginBottom: "1rem", display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "0.75rem" }}>
            <span style={{ fontSize: "0.9rem", color: "var(--muted)" }}>
              Select 2 to 5 offers to compare side-by-side ({selectedOfferIds.length} selected)
            </span>
            <button
              type="button"
              disabled={selectedOfferIds.length < 2}
              onClick={runComparison}
              style={{
                padding: "0.5rem 1rem",
                borderRadius: "6px",
                border: "none",
                background: selectedOfferIds.length >= 2 ? "var(--ok)" : "var(--border)",
                color: selectedOfferIds.length >= 2 ? "#000" : "var(--muted)",
                fontWeight: 700,
                cursor: selectedOfferIds.length >= 2 ? "pointer" : "not-allowed",
              }}
            >
              Compare Selected Offers
            </button>
          </div>
        )}

        {compareResult && (
          <div style={{ border: "1px solid var(--ok)", borderRadius: "8px", padding: "1rem", marginBottom: "1rem", background: "rgba(34,197,94,0.08)" }}>
            <strong>Comparison Summary ({compareResult.currency}):</strong> Price Spread: <strong>{compareResult.currency} {compareResult.price_spread}</strong>
            <div style={{ fontSize: "0.85rem", marginTop: "0.35rem" }}>
              Lowest Price Offer ID: <code>{compareResult.cheapest_offer_id}</code> • Shortest Duration Offer ID: <code>{compareResult.shortest_duration_offer_id}</code>
            </div>
          </div>
        )}

        <div style={{ display: "grid", gap: "0.75rem" }}>
          {offers.map((o) => {
            const isCheapest = compareResult?.cheapest_offer_id === o.id;
            const isShortest = compareResult?.shortest_duration_offer_id === o.id;
            return (
              <div key={o.id} style={{ border: isCheapest ? "1px solid var(--ok)" : "1px solid var(--border)", borderRadius: "8px", padding: "0.9rem", display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "0.75rem" }}>
                <label style={{ display: "flex", alignItems: "flex-start", gap: "0.65rem", cursor: "pointer", flex: 1 }}>
                  <input
                    type="checkbox"
                    checked={selectedOfferIds.includes(o.id)}
                    onChange={() => toggleOfferSelection(o.id)}
                    style={{ marginTop: "0.25rem" }}
                  />
                  <div>
                    <div style={{ display: "flex", gap: "0.5rem", alignItems: "center", flexWrap: "wrap" }}>
                      <strong>{o.title}</strong>
                      <span style={{ padding: "0.15rem 0.5rem", borderRadius: "999px", border: "1px solid var(--warn)", color: "var(--warn)", fontSize: "0.75rem", fontWeight: 700 }}>
                        {o.source_mode}
                      </span>
                      {isCheapest && (
                        <span style={{ padding: "0.15rem 0.5rem", borderRadius: "999px", background: "var(--ok)", color: "#000", fontSize: "0.75rem", fontWeight: 700 }}>
                          BEST PRICE
                        </span>
                      )}
                      {isShortest && (
                        <span style={{ padding: "0.15rem 0.5rem", borderRadius: "999px", background: "var(--accent)", color: "#000", fontSize: "0.75rem", fontWeight: 700 }}>
                          SHORTEST DURATION
                        </span>
                      )}
                    </div>
                    <div style={{ fontSize: "0.84rem", color: "var(--muted)", marginTop: "0.25rem" }}>
                      {o.vertical} • Duration: {o.duration_minutes} mins ({o.iana_timezone}) • {o.cancellation_policy}
                    </div>
                  </div>
                </label>
                <div style={{ textAlign: "right" }}>
                  <div style={{ fontSize: "1.1rem", fontWeight: 700, color: "var(--accent)" }}>
                    {o.currency} {o.total_price}
                  </div>
                  <div style={{ fontSize: "0.78rem", color: "var(--muted)" }}>
                    Base {o.unit_price} + Tax {o.taxes_and_fees}
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </section>
    </div>
  );
}