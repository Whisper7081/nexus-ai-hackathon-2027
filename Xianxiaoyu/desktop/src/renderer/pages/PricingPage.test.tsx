import { render, screen, fireEvent } from '@testing-library/react';
import { expect, it, vi } from 'vitest';
import * as api from '../api/pricing';
import PricingPage from './PricingPage';

it('recalculates the floor before recording a manual choice', async () => {
  render(<PricingPage offline />);
  fireEvent.click(await screen.findByText('按 ¥172 重新试算'));
  fireEvent.click(await screen.findByText('模拟采纳'));
  expect(screen.getByText(/模拟采纳.*到手/)).toBeInTheDocument();
  fireEvent.change(screen.getByLabelText('运费'), { target: { value: '15' } });
  expect(screen.queryByText('模拟采纳')).toBeNull();
  expect(await screen.findByText('按 ¥175 重新试算')).toBeInTheDocument();
  fireEvent.click(screen.getByLabelText('卖家承担运费'));
  expect(await screen.findByText('模拟采纳')).toBeInTheDocument();
  fireEvent.change(screen.getByLabelText('买家出价'), { target: { value: '-1' } });
  expect(screen.getByRole('alert')).toBeInTheDocument();
  expect(screen.queryByText('模拟采纳')).toBeNull();
});
it('does not offer approval if the desktop API fails', async () => {
  const request = vi.spyOn(api, 'preview').mockRejectedValue(new Error());
  render(<PricingPage />);
  expect(await screen.findByText(/试算失败/)).toBeInTheDocument();
  expect(request.mock.calls[0][0].event.offer_fen).toBe(16000);
  expect(screen.queryByText('模拟采纳')).toBeNull();
});
