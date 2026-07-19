---
version: "1.0.0"
revision_history:
  - date: "2026-07-19"
    author: "Estate Manager Team"
    change: "Initial version"
author: "Estate Manager Team"
approval_status: "Approved"
related_standards:
  - "docs/standards/CODING_STANDARDS.md"
  - "docs/standards/SECURITY_STANDARDS.md"
---

# UI Standards

## Overview

This document defines the UI standards for the Estate Manager platform. All frontend and mobile components must follow these standards to ensure consistency, accessibility, and usability.

## Design System

### Color Palette

| Purpose | Color | Hex |
|---------|-------|-----|
| Primary | Forest Green | #013220 |
| Secondary | Silver | #C0C0C0 |
| Accent | Safaricom Green | #35A839 |
| Success | Green | #22c55e |
| Warning | Amber | #f59e0b |
| Error | Red | #ef4444 |
| Info | Blue | #3b82f6 |

### Typography

- **Font Family**: Inter or Open Sans
- **Font Sizes**: 12px, 14px, 16px, 18px, 20px, 24px, 32px, 48px
- **Font Weights**: 400 (regular), 500 (medium), 600 (semibold), 700 (bold)

### Spacing

- **Grid System**: 4px/8px base unit
- **Scale**: 4, 8, 12, 16, 24, 32, 48, 64, 96, 128

### Breakpoints

| Name | Width |
|------|-------|
| Mobile | 0-640px |
| Tablet | 641-1024px |
| Desktop | 1025-1440px |
| Wide | 1441px+ |

## Components

### Design Principles

1. **Reusability**: Components should be reusable across the application
2. **Consistency**: All components follow the same patterns
3. **Accessibility**: All components meet WCAG 2.1 AA standards
4. **Performance**: Components are optimized for fast rendering

### Component Library

- **Framework**: shadcn/ui
- **State Management**: React Query + Zustand
- **Animations**: Framer Motion

### Form Components

```tsx
// Form with validation
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';

const schema = z.object({
  email: z.string().email('Invalid email address'),
  password: z.string().min(8, 'Password must be at least 8 characters'),
});

export function LoginForm() {
  const form = useForm({
    resolver: zodResolver(schema),
  });

  return (
    <form onSubmit={form.handleSubmit(onSubmit)}>
      <Input
        {...form.register('email')}
        error={form.formState.errors.email?.message}
      />
      <Input
        type="password"
        {...form.register('password')}
        error={form.formState.errors.password?.message}
      />
      <Button type="submit" loading={form.formState.isSubmitting}>
        Login
      </Button>
    </form>
  );
}
```

### Loading States

- **Skeleton Loaders**: Used for content loading
- **Spinners**: Used for action feedback
- **Progress Indicators**: Used for file uploads

### Error States

- **Inline Errors**: Field-level validation errors
- **Toast Notifications**: System-level errors
- **Error Pages**: 404, 500 pages

## Accessibility

### WCAG 2.1 AA Compliance

- **Color Contrast**: Minimum 4.5:1 for text
- **Keyboard Navigation**: All interactive elements accessible via keyboard
- **Screen Reader Support**: Proper ARIA labels and roles
- **Focus Management**: Visible focus indicators

### ARIA Attributes

```tsx
<button
  aria-label="Close dialog"
  aria-describedby="dialog-description"
  onClick={onClose}
>
  <XIcon />
</button>
```

## Responsive Design

### Mobile-First Approach

- Design for mobile first, then scale up
- Use CSS Grid and Flexbox for layouts
- Test on multiple device sizes

### Touch Targets

- Minimum 44x44 pixels for touch targets
- Adequate spacing between interactive elements

## Internationalization

### Language Support

- **Primary**: English
- **Secondary**: Swahili, French
- **RTL Support**: Not required (left-to-right only)

### Date/Number Formatting

```typescript
const formatCurrency = (amount: number) => {
  return new Intl.NumberFormat('en-KE', {
    style: 'currency',
    currency: 'KES',
  }).format(amount);
};
```

## Security Considerations

### Input Sanitization

- All user inputs sanitized before display
- XSS prevention via proper escaping
- File upload validation

### Authentication UI

- Secure password input (masked)
- Session timeout warnings
- MFA enrollment flows

## Related Documents

- [Coding Standards](CODING_STANDARDS.md)
- [Security Standards](SECURITY_STANDARDS.md)