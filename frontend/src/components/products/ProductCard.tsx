import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { 
  ShieldCheck, 
  Bookmark, 
  Layers, 
  ShoppingCart, 
  CheckCircle2, 
  Zap,
  Clock3,
  ExternalLink,
  Package,
  Star,
  Truck
} from 'lucide-react';
import { RecommendationItem } from '../../types';
import { api } from '../../services/api';
import { HumanApprovalModal } from '../checkout/HumanApprovalModal';

interface ProductCardProps {
  product: RecommendationItem;
  onCompareToggle?: (productId: string) => void;
  isCompared?: boolean;
}

export const ProductCard: React.FC<ProductCardProps> = ({
  product,
  onCompareToggle,
  isCompared
}) => {
  const [saved, setSaved] = useState(false);
  const [showCheckoutModal, setShowCheckoutModal] = useState(false);
  const [savingLoading, setSavingLoading] = useState(false);

  const handleSave = async () => {
    setSavingLoading(true);
    try {
      if (saved) {
        await api.removeSavedProduct(product.id || product.product_url || "");
        setSaved(false);
      } else {
        await api.saveProduct(product.id || product.product_url || "");
        setSaved(true);
      }
    } catch {
      // optimistic toggle
      setSaved(!saved);
    } finally {
      setSavingLoading(false);
    }
  };

  const badgeColor = {
    'Best Overall': 'bg-amber-100 text-amber-800 border-amber-300',
    'Best Value': 'bg-emerald-100 text-emerald-800 border-emerald-300',
    'Best Performance': 'bg-indigo-100 text-indigo-800 border-indigo-300',
    'Cheapest Suitable': 'bg-blue-100 text-blue-800 border-blue-300',
  }[product.badge || ''] || 'bg-slate-100 text-slate-700 border-slate-200';
  const specs = product.specifications || {};
  const keySpecs = [
    ['Processor', specs.cpu],
    ['Memory', specs.ram_gb != null ? `${specs.ram_gb} GB RAM` : undefined],
    ['Storage', specs.storage_gb != null ? `${specs.storage_gb} GB storage` : undefined],
    ['Graphics', specs.gpu],
    ['Display', specs.screen_size_inches != null ? `${specs.screen_size_inches}" display` : undefined],
    ['Battery', specs.battery_life_hours != null ? `${specs.battery_life_hours} hours` : undefined],
    ['Operating system', specs.os],
    ['Weight', specs.weight_kg != null ? `${specs.weight_kg} kg` : undefined],
    ['Warranty', product.warranty || (specs.warranty_months != null ? `${specs.warranty_months} months` : undefined)]
  ].filter((entry) => entry[1] !== undefined && entry[1] !== '') as Array<[string, string | number]>;
  const extraSpecs = Object.entries(specs.raw_specs || {}).filter(([, value]) =>
    ['string', 'number', 'boolean'].includes(typeof value)
  );
  const checkedAt = product.last_checked
    ? new Date(product.last_checked).toLocaleString()
    : undefined;

  return (
    <>
      <div className="bg-white rounded-2xl border border-slate-200 hover:border-indigo-300 shadow-sm hover:shadow-xl transition-all duration-300 flex flex-col overflow-hidden group">
        {/* Top Image & Badges */}
        <div className="relative h-52 bg-slate-100 overflow-hidden">
          {product.image_url ? (
            <img
              src={product.image_url}
              alt={product.name}
              className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500"
            />
          ) : (
            <div className="flex h-full flex-col items-center justify-center gap-2 text-slate-400">
              <Package className="h-10 w-10" />
              <span className="text-xs font-medium">Product image unavailable</span>
            </div>
          )}
          
          {/* Badge & Match Score */}
          <div className="absolute top-3 left-3 flex flex-wrap gap-1.5 items-center">
            {product.badge && (
              <span className={`px-2.5 py-1 text-xs font-bold rounded-lg border shadow-sm ${badgeColor}`}>
                {product.badge}
              </span>
            )}
            {product.score_overall != null && (
              <span className="px-2.5 py-1 text-xs font-bold rounded-lg bg-indigo-600 text-white shadow-sm flex items-center gap-1">
                <Zap className="w-3 h-3 fill-current" />
                {product.score_overall}% Match score
              </span>
            )}
          </div>

          {/* Quick Save Action */}
          <button
            onClick={handleSave}
            disabled={savingLoading}
            className={`absolute top-3 right-3 p-2 rounded-xl backdrop-blur-md shadow-sm transition-colors ${
              saved ? 'bg-amber-500 text-white' : 'bg-white/80 hover:bg-white text-slate-600 hover:text-amber-500'
            }`}
            title="Save for Later"
          >
            <Bookmark className={`w-4 h-4 ${saved ? 'fill-current' : ''}`} />
          </button>
        </div>

        {/* Card Body */}
        <div className="p-5 flex-1 flex flex-col justify-between">
          <div>
            {/* Brand & Seller */}
            <div className="flex items-center justify-between gap-3 text-xs text-slate-500 mb-1.5">
              <span className="font-semibold uppercase tracking-wider text-indigo-600">{product.brand || 'Product'}</span>
              <span className="truncate text-right">{product.seller || 'Seller not listed'}</span>
            </div>

            {/* Product Title */}
            <h3 className="font-bold text-slate-900 text-base leading-snug line-clamp-2 mb-2 group-hover:text-indigo-600 transition-colors">
              {product.name}
            </h3>

            {/* Price & Budget Status */}
            <div className="flex items-baseline gap-2 mb-3">
              <span className="text-2xl font-extrabold text-slate-900">
                ₹{product.price.toLocaleString()}
              </span>
              {product.original_price && product.original_price > product.price && (
                <span className="text-sm text-slate-400 line-through">
                  ₹{product.original_price.toLocaleString()}
                </span>
              )}
              {product.budget_status && <span className={`text-[11px] font-semibold px-2 py-0.5 rounded-full ${
                product.budget_status === 'Within Budget'
                  ? 'bg-emerald-50 text-emerald-700'
                  : 'bg-amber-50 text-amber-700'
              }`}>
                {product.budget_status}
              </span>}
            </div>

            <div className="flex flex-wrap gap-2 mb-3 text-xs text-slate-600">
              {product.rating != null && product.rating > 0 && (
                <span className="inline-flex items-center gap-1 rounded-lg bg-amber-50 px-2 py-1 font-semibold text-amber-800">
                  <Star className="h-3.5 w-3.5 fill-current" />
                  {product.rating.toFixed(1)}
                  {product.review_count != null && <span className="font-normal text-amber-700">({product.review_count.toLocaleString()} reviews)</span>}
                </span>
              )}
              {product.availability && product.availability !== 'Not listed' && (
                <span className="inline-flex items-center gap-1 rounded-lg bg-emerald-50 px-2 py-1 font-medium text-emerald-700">
                  <ShieldCheck className="h-3.5 w-3.5" /> {product.availability}
                </span>
              )}
              {product.discovery_source && (
                <span className="rounded-lg bg-slate-100 px-2 py-1 font-medium text-slate-600">
                  Found via {product.discovery_source}
                </span>
              )}
            </div>

            {keySpecs.length > 0 && (
              <dl className="mb-3 grid grid-cols-1 gap-2 rounded-xl border border-slate-100 bg-slate-50 p-3 text-xs sm:grid-cols-2">
                {keySpecs.slice(0, 6).map(([label, value]) => (
                  <div key={label} className="min-w-0">
                    <dt className="text-[10px] font-semibold uppercase tracking-wide text-slate-400">{label}</dt>
                    <dd className="truncate font-medium text-slate-700">{value}</dd>
                  </div>
                ))}
              </dl>
            )}

            {product.description && (
              <p className="mb-3 text-xs leading-relaxed text-slate-600 line-clamp-3">
                {product.description}
              </p>
            )}

            {product.recommendation_explanation && (
              <div className="bg-indigo-50/60 border border-indigo-100 rounded-xl p-3 mb-4 text-xs text-indigo-950 leading-relaxed">
                <span className="font-bold text-indigo-700 block mb-0.5 flex items-center gap-1">
                  <CheckCircle2 className="w-3.5 h-3.5 text-indigo-600" />
                  Why AI Recommends This:
                </span>
                <p className="line-clamp-2">{product.recommendation_explanation}</p>
              </div>
            )}

            <details className="mb-3 rounded-xl border border-slate-200 px-3 py-2 text-xs text-slate-600">
              <summary className="cursor-pointer font-semibold text-indigo-700">More product and seller details</summary>
              <div className="mt-3 space-y-3">
                {product.description && (
                  <div>
                    <p className="mb-1 font-semibold text-slate-700">Listing description</p>
                    <p className="whitespace-pre-line leading-relaxed">{product.description}</p>
                  </div>
                )}
                {(keySpecs.length > 6 || extraSpecs.length > 0) && (
                  <dl className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                    {[...keySpecs.slice(6), ...extraSpecs.map(([key, value]) => [
                      key.replaceAll('_', ' '),
                      String(value)
                    ] as [string, string])].map(([label, value]) => (
                      <div key={label}>
                        <dt className="capitalize text-slate-400">{label}</dt>
                        <dd className="font-medium text-slate-700">{value}</dd>
                      </div>
                    ))}
                  </dl>
                )}
                {product.delivery_info && (
                  <p className="flex items-start gap-1.5">
                    <Truck className="mt-0.5 h-3.5 w-3.5 shrink-0 text-indigo-500" />
                    <span>{product.delivery_info}</span>
                  </p>
                )}
                {product.return_policy && <p><span className="font-semibold">Returns:</span> {product.return_policy}</p>}
                <div className="grid grid-cols-2 gap-2 border-t border-slate-100 pt-2">
                  <span>Match score: <strong>{product.score_match}%</strong></span>
                  <span>Price score: <strong>{product.score_price}%</strong></span>
                  <span>Spec details listed: <strong>{product.score_spec_coverage != null ? `${product.score_spec_coverage}%` : 'Not assessed'}</strong></span>
                  <span>Review score: <strong>{product.rating != null && product.rating > 0 ? `${product.score_reviews}%` : 'Not assessed'}</strong></span>
                </div>
                {product.product_url && (
                  <a href={product.product_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 font-semibold text-indigo-600 hover:underline">
                    Open original product listing <ExternalLink className="h-3 w-3" />
                  </a>
                )}
                {product.sellers && product.sellers.length > 0 && (
                  <div>
                    <p className="mb-1 font-semibold text-slate-700">Seller listings</p>
                    <ul className="space-y-1.5">
                      {product.sellers.slice(0, 5).map((seller, index) => (
                        <li key={`${seller.source || seller.seller_name || 'seller'}-${index}`} className="flex flex-wrap items-center justify-between gap-2">
                          <span>{seller.seller_name || seller.source || 'Seller'}{seller.availability ? ` · ${seller.availability}` : ''}</span>
                          <span className="flex items-center gap-2">
                            {seller.price != null && <strong>₹{seller.price.toLocaleString()}</strong>}
                            {seller.product_url && (
                              <a href={seller.product_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-indigo-600 hover:underline">
                                Store <ExternalLink className="h-3 w-3" />
                              </a>
                            )}
                          </span>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
                {checkedAt && (
                  <p className="flex items-center gap-1.5 text-[11px] text-slate-400">
                    <Clock3 className="h-3.5 w-3.5" /> Listing processed {checkedAt}
                  </p>
                )}
              </div>
            </details>
          </div>

          {/* Action Buttons */}
          <div className="pt-3 border-t border-slate-100 flex items-center gap-2">
            <button
              onClick={() => onCompareToggle && onCompareToggle(product.id)}
              className={`p-2.5 rounded-xl border text-xs font-semibold flex items-center justify-center gap-1 transition-colors ${
                isCompared
                  ? 'bg-indigo-50 border-indigo-300 text-indigo-700'
                  : 'border-slate-200 text-slate-700 hover:bg-slate-50'
              }`}
              title="Add to Comparison"
            >
              <Layers className="w-4 h-4" />
              <span className="hidden sm:inline">Compare</span>
            </button>

            <Link
              to={`/products/${product.id}`}
              className="flex-1 py-2.5 px-3 bg-slate-100 hover:bg-slate-200 text-slate-800 rounded-xl text-xs font-semibold text-center transition-colors"
            >
              View Details
            </Link>

            <button
              onClick={() => setShowCheckoutModal(true)}
              className="py-2.5 px-3.5 bg-indigo-600 hover:bg-indigo-700 text-white rounded-xl text-xs font-semibold shadow-sm shadow-indigo-100 flex items-center justify-center gap-1.5 transition-colors"
            >
              <ShoppingCart className="w-3.5 h-3.5" />
              Buy
            </button>
          </div>
        </div>
      </div>

      {/* Human In The Loop Checkout Gate */}
      <HumanApprovalModal
        isOpen={showCheckoutModal}
        onClose={() => setShowCheckoutModal(false)}
        product={{
          id: product.id,
          name: product.name,
          brand: product.brand,
          price: product.price,
          seller: product.seller,
          image_url: product.image_url
        }}
      />
    </>
  );
};
