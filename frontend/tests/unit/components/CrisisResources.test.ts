import { describe, it, expect } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/svelte';
import CrisisResources from '$lib/components/CrisisResources.svelte';

describe('CrisisResources', () => {
  it('renders closed by default', () => {
    const { container } = render(CrisisResources);
    expect(screen.getByText('If you need help')).toBeInTheDocument();
    // <details> content stays in the DOM when closed; assert the open state.
    expect(container.querySelector('details')).not.toHaveAttribute('open');
  });

  it('shows resources when opened', async () => {
    render(CrisisResources);
    const summary = screen.getByText('If you need help');
    await fireEvent.click(summary);
    expect(screen.getByText('1800-599-0019')).toBeInTheDocument();
    expect(screen.getByText('+91 9152987821')).toBeInTheDocument();
    expect(screen.getByText('More helplines')).toBeInTheDocument();
  });

  it('toggles open/close on click', async () => {
    const { container } = render(CrisisResources);
    const summary = screen.getByText('If you need help');
    const details = container.querySelector('details')!;

    expect(details).not.toHaveAttribute('open');

    await fireEvent.click(summary);
    expect(details).toHaveAttribute('open');

    await fireEvent.click(summary);
    expect(details).not.toHaveAttribute('open');
  });
});
