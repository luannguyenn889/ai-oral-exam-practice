/**
 * Traps Tab / Shift+Tab keyboard focus inside an open modal dialog element.
 */
export function trapFocusInDialog(event: KeyboardEvent, dialog: HTMLElement | null): void {
  if (event.key !== 'Tab' || !dialog) return;

  const focusables = Array.from(
    dialog.querySelectorAll<HTMLElement>(
      'a[href], button:not(:disabled), input:not(:disabled), select:not(:disabled), textarea:not(:disabled), [tabindex]:not([tabindex="-1"])',
    ),
  ).filter((el) => el.offsetParent !== null || el.getClientRects().length > 0);

  if (focusables.length === 0) return;

  const first = focusables[0];
  const last = focusables[focusables.length - 1];

  if (event.shiftKey && document.activeElement === first) {
    event.preventDefault();
    last.focus();
  } else if (!event.shiftKey && document.activeElement === last) {
    event.preventDefault();
    first.focus();
  }
}

/**
 * Restores focus safely to the element that triggered a modal/dialog.
 */
export function restoreFocusElement(el: HTMLElement | null): void {
  if (el && typeof el.focus === 'function') {
    setTimeout(() => el.focus(), 0);
  }
}
