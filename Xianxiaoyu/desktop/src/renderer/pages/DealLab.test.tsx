import { render, screen, fireEvent } from '@testing-library/react';
import { expect, it, vi } from 'vitest';
import type { DealView } from '../../shared/deal';
import * as api from '../api/deal';
import { ApiError } from '../api/errors';
import DealLab from './DealLab';

it('binds a decision to the server revision and locks stale offers', async () => {
  const view: DealView = {
    revision: 'a',
    status: 'idle',
    terms: null,
    result: null,
    policy: {
      item_id: 'keyboard',
      version: 1,
      list_fen: 19900,
      min_net_fen: 16000,
      shipping_fen: 1200,
      fee_fen: 0,
    },
    history: [],
  };
  vi.spyOn(api, 'readDeal').mockResolvedValue(view);
  const send = vi
    .spyOn(api, 'submitDeal')
    .mockResolvedValueOnce({
      ...view,
      status: 'identified',
      revision: 'first',
      terms: { amount: 17200, payer: 'seller' },
    })
    .mockResolvedValueOnce({
      ...view,
      status: 'pending',
      revision: 'b',
      terms: { amount: 17200, payer: 'seller' },
    })
    .mockRejectedValueOnce(new ApiError('http', 409));
  render(<DealLab />);
  fireEvent.click(await screen.findByText('作为新消息分析'));
  const review = await screen.findByText('校验并申请审批');
  expect(screen.queryByText('模拟采纳')).toBeNull();
  fireEvent.click(review);
  expect(send).toHaveBeenCalledWith('first', { action: 'review' });
  const button = await screen.findByText('模拟采纳');
  expect(send).toHaveBeenCalledWith(
    'a',
    expect.objectContaining({ action: 'message', text: '172 包邮，现在拍' }),
  );
  const input = screen.getByLabelText('卖家运费');
  fireEvent.change(input, { target: { value: '15' } });
  expect(button).toBeDisabled();
  fireEvent.change(input, { target: { value: '12' } });
  fireEvent.click(button);
  expect(await screen.findByRole('alert')).toHaveTextContent('过期');
  expect(send).toHaveBeenLastCalledWith('b', { action: 'approve' });
  expect(button).toBeDisabled();
});
