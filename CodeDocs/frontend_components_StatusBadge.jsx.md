# Documentation: `frontend/src/components/StatusBadge.jsx`

## File Purpose Summary

The `StatusBadge` component is a small, reusable UI element that renders a colored badge/pill based on a status string. It maps known status values to visual variants (success/green, warning/yellow, error/red) and displays the status text. It is designed for use in session cards, health displays, and other status indicators throughout the app.

## Props

| Prop | Type | Required | Description |
|------|------|----------|-------------|
| `status` | `string` | Yes | The status value to display. Supported values: `'active'`, `'indexing'`, `'error'`, `'healthy'`, `'degraded'`. Any other value defaults to the `'warning'` variant. |

## Status-to-Variant Mapping

| Status Value | CSS Variant | Typical Visual |
|-------------|-------------|----------------|
| `'active'` | `badge-success` | Green |
| `'indexing'` | `badge-warning` | Yellow/Orange |
| `'error'` | `badge-error` | Red |
| `'healthy'` | `badge-success` | Green |
| `'degraded'` | `badge-warning` | Yellow/Orange |
| _(any other)_ | `badge-warning` | Yellow/Orange (fallback) |

## Line-by-Line Explanation

```jsx
export default function StatusBadge({ status }) {
```
**Line 1:** Defines and exports the `StatusBadge` functional component. Destructures the `status` prop.

```jsx
  const variants = {
    active: 'success',
    indexing: 'warning',
    error: 'error',
    healthy: 'success',
    degraded: 'warning',
  };
```
**Lines 2-8:** Defines a lookup object mapping status strings to badge variant names. These variant names correspond to CSS classes (`badge-success`, `badge-warning`, `badge-error`) that provide the appropriate color styling.

```jsx
  return (
    <span className={`badge badge-${variants[status] || 'warning'}`}>
      {status}
    </span>
  );
```
**Lines 10-14:** Renders a `<span>` element:
- `className` is constructed using a template literal:
  - Always includes the base `badge` class (provides shape, padding, font-size)
  - Adds a variant class (`badge-success`, `badge-warning`, or `badge-error`) based on the lookup
  - Falls back to `'warning'` if the status is not in the `variants` map (using `|| 'warning'`)
- Displays the raw status string as the badge text

```jsx
}
```
**Line 15:** Closes the function.

## React Patterns and Hooks Used

| Pattern | Description |
|---------|-------------|
| Presentational Component | Pure UI component with no state, effects, or side effects |
| Lookup Object Pattern | Uses a plain object as a map instead of if/else or switch for variant resolution — clean and easy to extend |
| Fallback with `||` | Provides a default variant when the status is not in the lookup map |
| Dynamic CSS Classes | Constructs class names dynamically using template literals |

## Usage Example

```jsx
<StatusBadge status="active" />
// Renders: <span class="badge badge-success">active</span>

<StatusBadge status="error" />
// Renders: <span class="badge badge-error">error</span>

<StatusBadge status="unknown" />
// Renders: <span class="badge badge-warning">unknown</span>
```

## Notes

- No hooks are used — this is a pure, stateless functional component.
- The component is imported in `ChatInterface.jsx` but never actually used in its JSX (dead import in that file).
- The `SessionList.jsx` implements its own inline badge logic rather than using this component — an opportunity for refactoring to use `StatusBadge` consistently.
- The component does not capitalize or transform the status text — it displays it exactly as received.
- Adding new statuses only requires adding an entry to the `variants` object.
