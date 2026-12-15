import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/svelte';
import DeleteModal from '$lib/components/DeleteModal.svelte';
import { deleteMessage } from '$lib/stores/journal';

vi.mock('$lib/stores/journal', () => ({
  deleteMessage: vi.fn().mockResolvedValue(undefined),
}));

describe('DeleteModal', () => {
  it('opens and shows warning', () => {
    render(DeleteModal, { props: { messageId: 1, onClose: vi.fn() } });
    expect(screen.getByText('Delete entry?')).toBeInTheDocument();
    expect(screen.getByText('This will also delete any reply. This cannot be undone.')).toBeInTheDocument();
  });

  it('calls deleteMessage on confirm', async () => {
    const onClose = vi.fn();
    render(DeleteModal, { props: { messageId: 42, onClose } });
    await fireEvent.click(screen.getByText('Delete'));
    expect(deleteMessage).toHaveBeenCalledWith(42);
    expect(onClose).toHaveBeenCalled();
  });

  it('calls onClose on cancel', async () => {
    const onClose = vi.fn();
    render(DeleteModal, { props: { messageId: 1, onClose } });
    await fireEvent.click(screen.getByText('Cancel'));
    expect(onClose).toHaveBeenCalled();
    expect(deleteMessage).not.toHaveBeenCalled();
  });

  it('closes when the dialog closes (Escape in a real browser)', async () => {
    const onClose = vi.fn();
    const { container } = render(DeleteModal, { props: { messageId: 1, onClose } });
    // jsdom never turns Escape into a dialog `close` event like browsers do,
    // so dispatch the event the component actually listens for.
    await fireEvent(container.querySelector('dialog')!, new Event('close'));
    expect(onClose).toHaveBeenCalled();
  });
});