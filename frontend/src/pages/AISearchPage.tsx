import React, { useState, useEffect } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { 
  Search, 
  Sparkles, 
  Loader2, 
  Cpu, 
  Layers, 
  ShieldAlert, 
  CheckCircle2,
  Clock3
} from 'lucide-react';
import { api } from '../services/api';
import { SearchWorkflowResult, AgentEvent } from '../types';
import { AgentTimeline } from '../components/agents/AgentTimeline';
import { ProductCard } from '../components/products/ProductCard';

export const AISearchPage: React.FC = () => {
  const location = useLocation();
  const navigate = useNavigate();

  const [query, setQuery] = useState('');
  const [budgetMax, setBudgetMax] = useState<number | undefined>(80000);
  const [searching, setSearching] = useState(false);
  const [events, setEvents] = useState<AgentEvent[]>([]);
  const [searchResult, setSearchResult] = useState<SearchWorkflowResult | null>(null);
  const [comparedIds, setComparedIds] = useState<string[]>([]);
  const [searchError, setSearchError] = useState<string | null>(null);
  const [searchErrorAt, setSearchErrorAt] = useState<string | null>(null);
  const [streamError, setStreamError] = useState<string | null>(null);

  // Parse query from URL if any
  useEffect(() => {
    const params = new URLSearchParams(location.search);
    const q = params.get('q');
    if (q) {
      setQuery(q);
      executeSearch(q, budgetMax);
    }
  }, [location.search]);

  const executeSearch = async (searchQuery: string, customBudget?: number) => {
    if (!searchQuery.trim()) return;
    setSearching(true);
    setEvents([]);
    setSearchResult(null);
    setSearchError(null);
    setSearchErrorAt(null);
    setStreamError(null);
    setComparedIds([]);

    const sessionId = crypto.randomUUID();
    let eventSource: EventSource | null = null;
    try {
      eventSource = new EventSource(`/api/v1/agents/stream/${sessionId}`);
      const streamReady = new Promise<void>((resolve) => {
        const timeoutId = window.setTimeout(resolve, 1500);
        const resolveReady = () => {
          window.clearTimeout(timeoutId);
          resolve();
        };
        eventSource!.onopen = resolveReady;
        eventSource!.onerror = () => {
          setStreamError('Live agent updates are unavailable; search results will still load.');
          resolveReady();
        };
      });
      eventSource.onmessage = (e) => {
        try {
          const parsed = JSON.parse(e.data);
          if (parsed && parsed.agent_name) {
            setEvents((prev) => [...prev, parsed]);
          }
        } catch (error) {
          console.error('Unable to parse agent stream event:', error);
        }
      };
      await streamReady;
    } catch (error) {
      console.error('Unable to connect to the agent event stream:', error);
      setStreamError('Live agent updates are unavailable; search results will still load.');
    }

    try {
      const res = await api.search(searchQuery, customBudget, sessionId);
      setSearchResult(res);
    } catch (error) {
      setSearchError(error instanceof Error ? error.message : 'Search failed. Please try again.');
      setSearchErrorAt(new Date().toISOString());
    } finally {
      setSearching(false);
      if (eventSource) eventSource.close();
    }
  };

  const handleCompareToggle = (id: string) => {
    setComparedIds(prev => 
      prev.includes(id) ? prev.filter(x => x !== id) : [...prev, id]
    );
  };

  return (
    <div className="space-y-8 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
      {/* Search Header */}
      <div className="bg-white rounded-3xl p-6 sm:p-8 border border-slate-200/90 shadow-sm">
        <div className="max-w-3xl mb-6">
          <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 tracking-tight mb-2">
            AI Shopping Search
          </h1>
          <p className="text-sm text-slate-500">
            Describe your ideal product, usage scenario, preferred hardware, and maximum budget.
          </p>
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            executeSearch(query, budgetMax);
          }}
          className="space-y-4"
        >
          <div className="flex flex-col sm:flex-row gap-3">
            <div className="flex-1 relative">
              <Search className="w-5 h-5 text-indigo-500 absolute left-4 top-3.5" />
              <input
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="e.g. Find me a laptop under ₹80,000 with 32GB RAM, 1TB SSD, good battery life, and suitable for AI development."
                className="w-full pl-12 pr-4 py-3 rounded-2xl border border-slate-200 focus:outline-none focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-500 text-sm"
              />
            </div>

            <div className="w-full sm:w-48 relative">
              <span className="text-xs font-semibold text-slate-400 absolute left-3 top-3.5">Budget ₹</span>
              <input
                type="number"
                value={budgetMax || ''}
                onChange={(e) => setBudgetMax(e.target.value ? parseFloat(e.target.value) : undefined)}
                placeholder="e.g. 80000"
                className="w-full pl-18 pr-4 py-3 rounded-2xl border border-slate-200 focus:outline-none focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-500 text-sm"
              />
            </div>

            <button
              type="submit"
              disabled={searching || !query.trim()}
              className="py-3 px-6 bg-indigo-600 hover:bg-indigo-700 text-white font-semibold rounded-2xl text-sm shadow-md shadow-indigo-100 transition-all flex items-center justify-center gap-2 shrink-0 disabled:opacity-60"
            >
              {searching ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
              Dispatch Swarm
            </button>
          </div>

          {/* Quick presets */}
          <div className="flex flex-wrap items-center gap-2 pt-1 text-xs text-slate-500">
            <span className="font-semibold text-slate-700">Quick queries:</span>
            {[
              "Laptop under ₹80,000 with 32GB RAM, 1TB SSD for AI",
              "ASUS TUF or Lenovo Legion gaming laptop under 1 Lakh",
              "Ultrabook under ₹65,000 with 16GB RAM and 8hr battery"
            ].map((preset, i) => (
              <button
                type="button"
                key={i}
                onClick={() => {
                  setQuery(preset);
                  executeSearch(preset, budgetMax);
                }}
                className="px-2.5 py-1 bg-slate-100 hover:bg-indigo-50 hover:text-indigo-700 rounded-lg text-slate-600 transition-colors"
              >
                {preset}
              </button>
            ))}
          </div>
        </form>
      </div>

      {streamError && (
        <div role="status" className="rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-800">
          {streamError}
        </div>
      )}

      {searchError && (
        <div role="alert" className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
          <p className="font-semibold">Search failed: {searchError}</p>
          {searchErrorAt && (
            <p className="mt-1 text-xs text-rose-600">
              At {new Date(searchErrorAt).toLocaleString()}
            </p>
          )}
        </div>
      )}

      {/* Real-Time Agent Activity & Telemetry Stream */}
      {(searching || events.length > 0) && (
        <AgentTimeline
          events={events}
          isComplete={!searching && searchResult !== null}
        />
      )}

      {searchResult?.conversational_content && (
        <section className="rounded-2xl border border-indigo-100 bg-gradient-to-br from-indigo-50 to-white p-5 shadow-sm sm:p-6">
          <h2 className="mb-3 flex items-center gap-2 text-base font-bold text-slate-900">
            <Sparkles className="h-4 w-4 text-indigo-600" />
            Shopping answer and recommendation
          </h2>
          <p className="whitespace-pre-line text-sm leading-7 text-slate-700">
            {searchResult.conversational_content}
          </p>
          {searchResult.transparency_statement && (
            <p className="mt-4 border-t border-indigo-100 pt-3 text-xs leading-5 text-slate-500">
              {searchResult.transparency_statement}
            </p>
          )}
        </section>
      )}

      {/* RAG Knowledge Grounding & Planner Constraints Card */}
      {searchResult && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {/* Extracted Requirements */}
          <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm md:col-span-1">
            <h3 className="font-bold text-slate-900 text-sm mb-3 flex items-center gap-2">
              <Cpu className="w-4 h-4 text-indigo-600" /> Planner Constraints
            </h3>
            <div className="space-y-2 text-xs">
              <div className="flex justify-between py-1 border-b border-slate-100">
                <span className="text-slate-500">Category:</span>
                <span className="font-semibold text-slate-900 uppercase">{searchResult.plan.category}</span>
              </div>
              <div className="flex justify-between py-1 border-b border-slate-100">
                <span className="text-slate-500">Max Budget:</span>
                <span className="font-semibold text-emerald-600">₹{searchResult.plan.budget_max?.toLocaleString() || 'Unspecified'}</span>
              </div>
              <div className="py-1">
                <span className="text-slate-500 block mb-1">Required Features:</span>
                <div className="flex flex-wrap gap-1">
                  {searchResult.plan.required_features.map((f, i) => (
                    <span key={i} className="px-2 py-0.5 rounded-md bg-indigo-50 text-indigo-700 font-medium">
                      {f}
                    </span>
                  ))}
                </div>
              </div>
            </div>
          </div>

          {/* RAG Grounded Answer */}
          {searchResult.rag_insight && (
            <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm md:col-span-2">
              <h3 className="font-bold text-slate-900 text-sm mb-2 flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-emerald-600" /> Grounded Technical Knowledge
              </h3>
              <p className="text-xs text-slate-600 leading-relaxed mb-3">
                {searchResult.rag_insight.answer}
              </p>
              {searchResult.rag_insight.citations?.length > 0 && (
                <div className="text-[11px] text-slate-400 space-y-1">
                  <span className="font-semibold text-slate-500 block">Verified Traceable Sources:</span>
                  {searchResult.rag_insight.citations.map((c, idx) => (
                    <div key={idx} className="flex items-center gap-2">
                      <span className="text-indigo-600 truncate underline">{c.title}</span>
                      <span className="text-slate-400">({(c.score * 100).toFixed(0)}% match)</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* Flagged Suspicious Items Warning (Trust Agent) */}
      {searchResult?.flagged_products && searchResult.flagged_products.length > 0 && (
        <div className="bg-rose-50/80 border border-rose-200 rounded-2xl p-5 text-xs text-rose-950">
          <div className="flex items-center gap-2 font-bold text-rose-800 text-sm mb-2">
            <ShieldAlert className="w-5 h-5 text-rose-600" />
            Product Safety Agent: {searchResult.flagged_products.length} Listing(s) Flagged as Suspicious
          </div>
          <p className="mb-3 text-rose-700">
            The safety agent detected suspiciously low pricing, unverified sellers, or missing warranty terms. These items were quarantined and excluded from top recommendations.
          </p>
          <div className="space-y-1.5">
            {searchResult.flagged_products.map((fp, i) => (
              <div key={i} className="flex items-center justify-between bg-white/70 p-2.5 rounded-xl border border-rose-200/60">
                <span className="font-semibold text-slate-900 truncate max-w-md">{fp.name} (₹{fp.price?.toLocaleString()})</span>
                <span className="text-rose-600 font-medium">⚠️ {fp.trust_warnings?.[0] || 'Unverified claims'}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Ranked Product Results */}
      {searchResult && (
        <div>
          <div className="mb-6 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
              <div>
              <h2 className="text-xl font-bold text-slate-900">
                Search Results ({searchResult.ranked_products.length})
              </h2>
              <p className="text-xs text-slate-500">
                Results for “{searchResult.query}” · Ranked by relevance, price, specifications, reviews, and seller information.
              </p>
              </div>
              <div className="flex flex-wrap gap-x-4 gap-y-2 text-xs text-slate-500">
                {searchResult.searched_at && (
                  <span className="inline-flex items-center gap-1.5">
                    <Clock3 className="h-3.5 w-3.5 text-indigo-500" />
                    Searched {new Date(searchResult.searched_at).toLocaleString()}
                  </span>
                )}
                {searchResult.duration_ms != null && (
                  <span>Completed in {(searchResult.duration_ms / 1000).toFixed(1)}s</span>
                )}
              </div>
            </div>

            {searchResult.sources_status && searchResult.sources_status.length > 0 && (
              <div className="mt-4 flex flex-wrap gap-2 border-t border-slate-100 pt-4">
                {searchResult.sources_status.map((source) => (
                  <span
                    key={source.name}
                    className={`rounded-lg px-2.5 py-1.5 text-xs ${
                      source.status === 'unavailable'
                        ? 'bg-amber-50 text-amber-800'
                        : 'bg-slate-100 text-slate-700'
                    }`}
                  >
                    <strong>{source.name}</strong>
                    <span className="ml-1.5">
                      {source.status === 'unavailable' ? 'unavailable' : `${source.products_count} matches`}
                    </span>
                  </span>
                ))}
              </div>
            )}

            {searchResult.merchant_sources && searchResult.merchant_sources.length > 0 && (
              <div className="mt-4 border-t border-slate-100 pt-4">
                <p className="mb-2 text-xs font-semibold text-slate-600">
                  Retailer websites with matching products
                </p>
                <div className="flex flex-wrap gap-2">
                  {searchResult.merchant_sources.map((source) => (
                    <span
                      key={source.name}
                      className="rounded-lg border border-emerald-100 bg-emerald-50 px-2.5 py-1.5 text-xs text-emerald-800"
                    >
                      <strong>{source.name}</strong>
                      <span className="ml-1.5">{source.products_count} products</span>
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>

          {Object.values(searchResult.comparison_highlights || {}).some(Boolean) && (
            <div className="mb-5 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
              {[
                ["Best overall", searchResult.comparison_highlights?.best_overall],
                ["Best value", searchResult.comparison_highlights?.best_value],
                ["Best performance", searchResult.comparison_highlights?.best_performance],
                ["Lowest listed price", searchResult.comparison_highlights?.cheapest_suitable],
              ].filter(([, name]) => Boolean(name)).map(([label, name]) => (
                <div key={label} className="rounded-xl border border-slate-200 bg-white p-3 shadow-sm">
                  <p className="mb-1 text-[10px] font-bold uppercase tracking-wide text-indigo-600">{label}</p>
                  <p className="line-clamp-2 text-sm font-semibold text-slate-800">{name}</p>
                </div>
              ))}
            </div>
          )}

          <div className="mb-6 flex items-center justify-between gap-4">
            {comparedIds.length > 0 && (
              <button
                onClick={() => navigate(`/compare?ids=${comparedIds.join(',')}`)}
                className="px-4 py-2 bg-indigo-600 text-white rounded-xl text-xs font-semibold shadow-sm flex items-center gap-1.5"
              >
                <Layers className="w-4 h-4" /> Compare Selected ({comparedIds.length})
              </button>
            )}
          </div>

          {searchResult.ranked_products.length > 0 ? (
            <div className="grid grid-cols-1 gap-6 md:grid-cols-2 xl:grid-cols-3">
              {searchResult.ranked_products.map((product, idx) => (
                <ProductCard
                  key={product.id || `${product.name}-${idx}`}
                  product={product}
                  isCompared={comparedIds.includes(product.id)}
                  onCompareToggle={handleCompareToggle}
                />
              ))}
            </div>
          ) : (
            <div className="rounded-2xl border border-dashed border-slate-300 bg-white px-6 py-12 text-center">
              <Search className="mx-auto mb-3 h-8 w-8 text-slate-300" />
              <h3 className="font-semibold text-slate-800">No matching products found</h3>
              <p className="mt-1 text-sm text-slate-500">Try a broader query or adjust your budget to see more options.</p>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
