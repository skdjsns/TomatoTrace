import { render, screen, fireEvent } from '@testing-library/react';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import { expect, it, vi } from 'vitest';
import { EvidencePage } from './EvidencePage';
it('switches from a correction to the original immutable evidence version', async () => {
  vi.stubGlobal('fetch', vi.fn(async () => ({ok:true, json:async()=>({items:[
    {audit_version:2, status:'sufficient',recommendation:'新建议'},
    {audit_version:1, status:'superseded',recommendation:'原始建议'}]})})));
  try {
    render(<MemoryRouter initialEntries={['/e/abc']}><Routes><Route path="/e/:sessionId" element={<EvidencePage/>}/></Routes></MemoryRouter>);
    expect(await screen.findByText('新建议')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button',{name:/v1/}));
    expect(screen.getByText('原始建议')).toBeInTheDocument();
    expect(screen.queryByText('新建议')).toBeNull();
  } finally { vi.unstubAllGlobals(); }
});
