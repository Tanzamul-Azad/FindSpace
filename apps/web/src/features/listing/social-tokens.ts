// The PNG renderer runs outside the document and cannot resolve CSS custom properties.
// Use the light palette from packages/ui/src/styles.css for shared images.
export const social = {
  surface: '#ffffff',
  ink: '#0f1f34',
  navy: '#1a3358',
  muted: '#4d596b',
  line: '#e3e6ec',
  sky: '#edf2f9',
} as const;
