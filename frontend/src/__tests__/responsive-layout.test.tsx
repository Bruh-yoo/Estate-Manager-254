import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import '@testing-library/jest-dom';
import fs from 'fs';
import path from 'path';

jest.mock('next/headers', () => ({
  headers: jest.fn(async () => new Headers()),
}));

jest.mock('@/styles/index.css', () => ({}));
jest.mock('@/app/globals.css', () => ({}));

jest.mock('next/navigation', () => ({
  useRouter: () => ({ push: jest.fn(), replace: jest.fn() }),
  usePathname: () => '/estate-manager-dashboard',
}));

describe('Mobile and orientation responsive alignment', () => {
  it('exports cover viewport without disabling user zoom in RootLayout', async () => {
    const layoutMod = await import('@/app/layout');
    expect(layoutMod.viewport).toEqual({
      width: 'device-width',
      initialScale: 1,
      viewportFit: 'cover',
    });
  });

  it('configures Expo mobile app for portrait and landscape on iOS and Android', () => {
    const appJsonPath = path.resolve(__dirname, '../../../mobile/app.json');
    const appJson = JSON.parse(fs.readFileSync(appJsonPath, 'utf-8'));
    expect(appJson.expo.orientation).toBe('default');
    expect(appJson.expo.ios.supportsTablet).toBe(true);
    expect(appJson.expo.ios.requireFullScreen).toBe(false);
    expect(appJson.expo.ios.infoPlist.UISupportedInterfaceOrientations).toEqual(
      expect.arrayContaining([
        'UIInterfaceOrientationPortrait',
        'UIInterfaceOrientationLandscapeLeft',
        'UIInterfaceOrientationLandscapeRight',
      ])
    );
    expect(appJson.expo.android.edgeToEdgeEnabled).toBe(true);
    expect(appJson.expo.android.softwareKeyboardLayoutMode).toBe('resize');
  });

  it('renders AppLayout using dynamic viewport height and safe-area insets', async () => {
    const AppLayout = (await import('@/components/AppLayout')).default;
    const { container } = render(
      <AppLayout activeRoute="/estate-manager-dashboard">
        <div>Portal Content</div>
      </AppLayout>
    );
    const shell = container.querySelector('[data-app-shell]');
    expect(shell).not.toBeNull();
    expect(shell?.className).toContain('min-h-dvh');
    expect(shell?.className).not.toContain('h-screen');
    expect(screen.getByText('Portal Content')).toBeInTheDocument();
  });

  it('bounds Topbar notification and user menu dropdown widths to prevent mobile horizontal overflow', async () => {
    const Topbar = (await import('@/components/Topbar')).default;
    const { container } = render(
      <Topbar
        sidebarCollapsed={false}
        mobileSidebarOpen={false}
        onSidebarCollapse={jest.fn()}
        onMobileMenuToggle={jest.fn()}
      />
    );
    fireEvent.click(screen.getByLabelText('Notifications'));
    const notifPopover = container.querySelector('.scale-in');
    expect(notifPopover).not.toBeNull();
    expect(notifPopover?.className).toContain('w-[min(20rem,calc(100dvw-1.5rem))]');

    const expandedButtons = container.querySelectorAll('button[aria-expanded]');
    const userMenuBtn = expandedButtons[expandedButtons.length - 1];
    expect(userMenuBtn).toBeDefined();
    fireEvent.click(userMenuBtn);
    const popovers = container.querySelectorAll('.scale-in');
    const userPopover = popovers[popovers.length - 1];
    expect(userPopover?.className).toContain('w-[min(12rem,calc(100dvw-1.5rem))]');
  });

  it('renders Sidebar drawer with dynamic viewport height, 85vw cap, and safe-area padding', async () => {
    const Sidebar = (await import('@/components/Sidebar')).default;
    const { container } = render(
      <Sidebar
        collapsed={false}
        mobileOpen={true}
        onMobileClose={jest.fn()}
        activeRoute="/estate-manager-dashboard"
      />
    );
    const aside = container.querySelector('aside');
    const nav = container.querySelector('nav');
    expect(aside).not.toBeNull();
    expect(aside?.className).toContain('h-dvh');
    expect(aside?.className).toContain('max-w-[85vw]');
    expect(aside?.className).toContain('pt-[env(safe-area-inset-top,0px)]');
    expect(aside?.className).toContain('pb-[env(safe-area-inset-bottom,0px)]');
    expect(aside?.className).toContain('pl-[env(safe-area-inset-left,0px)]');
    expect(aside?.className).toContain('translate-x-0');
    expect(nav?.className).toContain('overscroll-contain');
  });

  it('constrains DialogContent inside safe-area dvh height and overscroll-contain', async () => {
    const { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } =
      await import('@/components/ui/dialog');
    render(
      <Dialog open={true}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Orientation Modal</DialogTitle>
            <DialogDescription>Scrollable in short landscape viewports</DialogDescription>
          </DialogHeader>
          <div>Modal Body</div>
        </DialogContent>
      </Dialog>
    );
    const dialog = screen.getByRole('dialog');
    expect(dialog.className).toContain('w-[calc(100%-2rem)]');
    expect(dialog.className).toContain(
      'max-h-[calc(100dvh-2rem-env(safe-area-inset-top,0px)-env(safe-area-inset-bottom,0px))]'
    );
    expect(dialog.className).toContain('overflow-y-auto');
    expect(dialog.className).toContain('overscroll-contain');
    const closeBtn = screen.getByRole('button', { name: 'Close' });
    expect(closeBtn.className).toContain('h-10 w-10');
  });

  it('applies bottom and horizontal safe-area insets to PoweredByFooter', async () => {
    const PoweredByFooter = (await import('@/components/layout/PoweredByFooter')).default;
    render(<PoweredByFooter root />);
    const footer = screen.getByRole('contentinfo', { name: 'HATech Intelligence footer' });
    expect(footer).toHaveAttribute('data-root-footer', '');
    expect(footer.style.paddingTop).toBe('0.5rem');

    const footerSrc = fs.readFileSync(
      path.resolve(__dirname, '../components/layout/PoweredByFooter.tsx'),
      'utf-8'
    );
    expect(footerSrc).toContain('safe-area-inset-bottom');
    expect(footerSrc).toContain('safe-area-inset-left');
    expect(footerSrc).toContain('safe-area-inset-right');
  });

  it('renders SignUpLoginPage with min-h-dvh, overflow-x-clip, and tab switching', async () => {
    const SignUpLoginPage = (await import('@/app/sign-up-login-screen/page')).default;
    const { container } = render(<SignUpLoginPage />);
    const wrapper = container.firstElementChild;
    expect(wrapper?.className).toContain('min-h-dvh');
    expect(wrapper?.className).toContain('overflow-x-clip');
    expect(screen.getByText('Welcome back')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Register' }));
    expect(screen.getByText('Create account')).toBeInTheDocument();
  });

  it('defines touch target, wrapping, and compact landscape CSS rules in globals.css', () => {
    const cssPath = path.resolve(__dirname, '../app/globals.css');
    const css = fs.readFileSync(cssPath, 'utf-8');
    expect(css).toContain('-webkit-text-size-adjust: 100%');
    expect(css).toContain('scroll-padding-bottom');
    expect(css).toContain('overflow-wrap: break-word');
    expect(css).toContain('@media (pointer: coarse)');
    expect(css).toContain('min-block-size: 44px');
    expect(css).toContain('@media (orientation: landscape) and (max-height: 500px)');
    expect(css).toContain('--topbar-height: 52px');
  });

  it('configures orientation- and safe-area-aware components across mobile packages', () => {
    const rootDir = path.resolve(__dirname, '../../..');
    const responsiveScreen = fs.readFileSync(
      path.join(rootDir, 'mobile/src/components/ResponsiveScreen.tsx'),
      'utf-8'
    );
    expect(responsiveScreen).toContain('SafeAreaView');
    expect(responsiveScreen).toContain('useWindowDimensions');
    expect(responsiveScreen).toContain('width > height');
    expect(responsiveScreen).toContain('KeyboardAvoidingView');

    const errorBoundary = fs.readFileSync(
      path.join(rootDir, 'mobile/src/components/ErrorBoundary.tsx'),
      'utf-8'
    );
    expect(errorBoundary).toContain('SafeAreaView');
    expect(errorBoundary).toContain('Pressable');
    expect(errorBoundary).toContain('minHeight: 48');

    const rootNav = fs.readFileSync(
      path.join(rootDir, 'frontend-mobile/src/navigation/RootNavigator.tsx'),
      'utf-8'
    );
    expect(rootNav).toContain('SafeAreaProvider');
    expect(rootNav).toContain('SafeAreaView');
    expect(rootNav).toContain("tabBarLabelPosition: isLandscape ? 'beside-icon' : 'below-icon'");
    expect(rootNav.match(/\bsignUp:\s*async/g)?.length ?? 0).toBe(1);
  });
});
