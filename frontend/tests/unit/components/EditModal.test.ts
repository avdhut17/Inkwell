import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/svelte';
import EditModal from '$lib/components/EditModal.svelte';
import { updateMessage } from '$lib/stores/journal';

vi.mock('$lib/stores/journal', () => ({
  updateMessage: vi.fn().mockResolvedValue({ id: 1, content: 'updated' }),
}));

describe('EditModal', () => {
  it('opens with current content', () => {
    render(EditModal, { props: { messageId: 1, content: 'original content', onClose: vi.fn() } });
    expect(screen.getByDisplayValue('original content')).toBeInTheDocument();
  });

  it('calls updateMessage on submit', async () => {
    const onClose = vi.fn();
    render(EditModal, { props: { messageId: 1, content: 'original', onClose } });
    const textarea = screen.getByDisplayValue('original');
    await fireEvent.input(textarea, { target: { value: 'updated content' } });
    await fireEvent.click(screen.getByText('Save changes'));
    expect(updateMessage).toHaveBeenCalledWith(1, 'updated content');
    expect(onClose).toHaveBeenCalled();
  });

  it('does not submit empty content', async () => {
    const onClose = vi.fn();
    render(EditModal, { props: { messageId: 1, content: 'original', onClose } });
    const textarea = screen.getByDisplayValue('original');
    await fireEvent.input(textarea, { target: { value: '' } });
    await fireEvent.click(screen.getByText('Save changes'));
    expect(updateMessage).not.toHaveBeenCalled();
  });

  it('closes on cancel', async () => {
    const onClose = vi.fn();
    render(EditModal, { props: { messageId: 1, content: 'original', onClose } });
    await fireEvent.click(screen.getByText('Cancel'));
    expect(onClose).toHaveBeenCalled();
    expect(updateMessage).not.toHaveBeenCalled();
  });

  it('closes when the dialog closes (Escape in a real browser)', async () => {
    const onClose = vi.fn();
    const { container } = render(EditModal, { props: { messageId: 1, content: 'original', onClose } });
    // jsdom never turns Escape into a dialog `close` event like browsers do,
    // so dispatch the event the component actually listens for.
    await fireEvent(container.querySelector('dialog')!, new Event('close'));
    expect(onClose).toHaveBeenCalled();
  });
});