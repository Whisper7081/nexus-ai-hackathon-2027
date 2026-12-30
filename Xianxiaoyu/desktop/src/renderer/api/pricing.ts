import type { PreviewInput, PreviewResult } from '../../shared/pricing';
import { request } from './client';

export function preview(input: PreviewInput, signal: AbortSignal) {
  return request<PreviewResult>('/api/pricing/preview', { method: 'POST', body: input, signal });
}

// 单文件版仅支持表单提供的单件、已知费用、人工复核模式。
export async function offlinePreview({ event, policy }: PreviewInput): Promise<PreviewResult> {
  const costs = policy.fee_fen + (event.shipping_paid_by === 'seller' ? policy.shipping_fen : 0);
  const floor = policy.min_net_fen + costs;
  const conflict = floor > policy.list_fen;
  const block = !conflict && event.offer_fen < floor;
  return {
    decision: block ? 'block' : 'review',
    reason: conflict ? 'check_list_price' : block ? 'below_min_net' : 'owner_confirmation',
    net_fen: event.offer_fen - costs,
    counter_floor_fen: conflict ? null : floor,
    reply_preview: null,
  };
}
