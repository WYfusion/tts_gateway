# UI Design Skill: Apple / Cupertino Style Guidelines

When generating or refactoring React/Next.js UI components, you MUST adhere strictly to the Apple Human Interface Guidelines (HIG) visual style:

1. **Glassmorphism:** Use deep background blurs (`backdrop-blur-2xl`) with highly transparent surface colors (e.g., `bg-white/40` to `bg-white/70`).
2. **Subtle Elevation:** Cards and modals must have a 1px highly transparent inner/outer border (`border border-white/30 dark:border-white/10`) to define edges, combined with soft, large-spread shadows (`shadow-2xl shadow-black/5`).
3. **Typography Mastery:** Rely on `font-weight` and text color (opacity/gray tones) for hierarchy. Primary text should be high contrast, secondary text muted (`text-neutral-500`). Use generous line-height (`leading-relaxed`).
4. **Spacing & Curves:** Apply aggressive padding (`p-6` to `p-10`) for a spacious layout. Use large border radii (`rounded-3xl` for containers, `rounded-xl` for inner elements) to simulate Squircles.
5. **Spring Physics:** All buttons and interactive elements must have a scale-down effect on press (`active:scale-[0.97] transition-transform duration-200 ease-out`).