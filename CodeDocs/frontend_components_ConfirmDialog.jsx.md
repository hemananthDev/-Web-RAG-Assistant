# Documentation: `frontend/src/components/ConfirmDialog.jsx`

## File Purpose Summary

The `ConfirmDialog` component is a reusable modal confirmation dialog. It presents a title, message, and two action buttons (Cancel and Confirm). It uses a backdrop overlay pattern — clicking outside the dialog dismisses it. This component is used for destructive actions like deleting sessions or clearing chat history.

## Props

| Prop | Type | Required | Default | Description |
|------|------|----------|---------|-------------|
| `title` | `string` | Yes | — | The dialog heading text (e.g., "Delete Session") |
| `message` | `string` | Yes | — | The descriptive body text explaining the action and its consequences |
| `confirmLabel` | `string` | No | `'Confirm'` | Text for the confirm/action button (e.g., "Delete", "Clear") |
| `onConfirm` | `function` | Yes | — | Callback executed when the user clicks the confirm button |
| `onCancel` | `function` | Yes | — | Callback executed when the user clicks Cancel or the overlay background |

## Line-by-Line Explanation

```jsx
export default function ConfirmDialog({ title, message, confirmLabel, onConfirm, onCancel }) {
```
**Line 1:** Defines and exports the `ConfirmDialog` functional component. Destructures all five props from the props object.

```jsx
  return (
    <div className="dialog-overlay" onClick={onCancel} role="dialog" aria-modal="true">
```
**Lines 2-3:** The overlay/backdrop div:
- `className="dialog-overlay"` — styled as a semi-transparent full-screen backdrop (typically with `position: fixed` and a dark background)
- `onClick={onCancel}` — clicking anywhere on the overlay (outside the dialog) triggers cancel/dismiss
- `role="dialog"` — ARIA role indicating this is a dialog widget for screen readers
- `aria-modal="true"` — tells assistive technology that this dialog is modal (content behind it is inert)

```jsx
      <div className="dialog" onClick={(e) => e.stopPropagation()}>
```
**Line 4:** The actual dialog content box:
- `onClick={(e) => e.stopPropagation()}` — prevents clicks inside the dialog from bubbling up to the overlay (which would trigger `onCancel`). This is essential for the "click outside to dismiss" pattern to work correctly.

```jsx
        <h3>{title}</h3>
```
**Line 5:** Renders the dialog title as an h3 heading.

```jsx
        <p>{message}</p>
```
**Line 6:** Renders the descriptive message as a paragraph.

```jsx
        <div className="dialog-actions">
```
**Line 7:** Container for the action buttons, typically styled with flexbox and right-aligned.

```jsx
          <button className="btn btn-secondary" onClick={onCancel}>
            Cancel
          </button>
```
**Lines 8-10:** Cancel button — styled as secondary (less visually prominent). Calls `onCancel` which typically closes the dialog by setting the parent's state to hide it.

```jsx
          <button className="btn btn-danger" onClick={onConfirm}>
            {confirmLabel || 'Confirm'}
          </button>
```
**Lines 11-13:** Confirm/action button:
- Styled as danger (typically red) to indicate a destructive action
- Uses `confirmLabel` prop for the text, falling back to `'Confirm'` if not provided
- Calls `onConfirm` which triggers the actual action (delete, clear, etc.)

```jsx
        </div>
      </div>
    </div>
  );
}
```
**Lines 14-17:** Closes the dialog-actions div, dialog div, overlay div, return statement, and function.

## React Patterns and Hooks Used

| Pattern | Description |
|---------|-------------|
| Presentational Component | Pure UI component with no internal state or side effects — entirely controlled by props |
| Event Propagation Control | `e.stopPropagation()` on the inner dialog prevents overlay click-to-dismiss from firing when clicking inside |
| Default Props via `||` | `confirmLabel || 'Confirm'` provides a fallback without using `defaultProps` |
| Modal Overlay Pattern | Full-screen overlay that intercepts clicks outside the dialog to dismiss it |
| ARIA Attributes | `role="dialog"` and `aria-modal="true"` for accessibility compliance |
| Callback Props | All behavior is delegated to parent via `onConfirm` and `onCancel` callbacks |

## Accessibility

- `role="dialog"` — identifies the element as a dialog to assistive technologies
- `aria-modal="true"` — indicates that interaction with elements outside the dialog is blocked
- **Missing:** `aria-labelledby` (should reference the title element) and `aria-describedby` (should reference the message). Adding these would improve screen reader experience.
- **Missing:** Focus trap — keyboard users can tab out of the dialog to elements behind the overlay. A production implementation should trap focus within the dialog.
- **Missing:** Escape key handler — pressing Escape should dismiss the dialog (common UX convention).

## Notes

- This component is stateless — its visibility is controlled entirely by conditional rendering in the parent component (e.g., `{showDialog && <ConfirmDialog ... />}`).
- No hooks are used — this is a pure functional component.
- The component does not handle its own mounting/unmounting animations. CSS transitions on the `dialog-overlay` class could add fade-in/out effects.
- The confirm button is always styled as "danger" — if this dialog were used for non-destructive confirmations, a variant prop for button style would be needed.
