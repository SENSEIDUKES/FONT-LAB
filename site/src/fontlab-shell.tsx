import type { ReactNode, Ref } from "react";
import { ArrowLeft, Download, FlaskConical, Moon, Sun, Type } from "lucide-react";
import {
  SEIAppHeader,
  SEIAppShell,
  SEIBottomNavigation,
  SEIButton,
  cn,
  seiButtonVariants,
  type SEIBottomNavigationItem,
} from "@seihouse/ui";

import type { FontLabTheme } from "./theme";

export type FontLabNavId = "fonts" | "lab" | "download";

export interface FontLabHeaderBarProps {
  /** Base relative path back to repository root, e.g. "./", "../", "../../", "../../../". */
  baseHref?: string;
  /** Current screen/context name displayed beside the brand. */
  contextLabel?: string;
  /** Optional explicit back destination on deep subpages. */
  backHref?: string;
  /** Accessible + short visible label for back action (default "Back to Font Lab"). */
  backLabel?: string;
  /** Handler when tapping brand on the homepage (resets to Fonts / Normal). */
  onBrandClick?: () => void;
  /** Current Day/Night theme. */
  theme?: FontLabTheme;
  /** Toggle Day/Night callback. If omitted, theme toggle button is hidden. */
  onToggleTheme?: () => void;
  /** Extra compact actions placed before the theme toggle. */
  actions?: ReactNode;
}

export function FontLabHeaderBar({
  baseHref = "./",
  contextLabel,
  backHref,
  backLabel = "Back to Font Lab",
  onBrandClick,
  theme = "night",
  onToggleTheme,
  actions,
}: FontLabHeaderBarProps) {
  const isDay = theme === "day";
  const normalizedBase = baseHref.endsWith("/") ? baseHref : `${baseHref}/`;
  const homeHref = `${normalizedBase}index.html`;

  const brandMark = (
    <span className="fl-brand-mark" aria-hidden="true">
      S.
    </span>
  );

  const brandName = (
    <span className="fl-brand-stack">
      <span className="fl-brand-name">SEIHOUSE</span>
      <span className="fl-brand-sub">FONT LAB</span>
    </span>
  );

  return (
    <SEIAppHeader
      landmark="none"
      sticky={false}
      safeArea={true}
      divider={false}
      className="bg-transparent backdrop-blur-none"
      innerClassName="mx-auto max-w-[70rem] min-h-13 sm:min-h-14 py-1.5"
      navigationTrigger={
        backHref ? (
          <a
            href={backHref}
            aria-label={backLabel}
            className={cn(
              seiButtonVariants({ variant: "ghost", size: "sm" }),
              "h-9 min-h-9 min-w-9 px-2 text-[var(--sh-text-muted)] hover:text-[var(--sh-text-primary)]",
            )}
          >
            <ArrowLeft className="size-4 shrink-0" aria-hidden="true" />
            <span className="sr-only">{backLabel}</span>
          </a>
        ) : undefined
      }
      navigationTriggerVisibility="always"
      branding={
        onBrandClick ? (
          brandMark
        ) : (
          <a
            href={homeHref}
            aria-label="SEIHouse Font Lab home"
            className="inline-flex items-center gap-2 no-underline text-inherit rounded-lg focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--sh-focus-ring)]"
          >
            {brandMark}
          </a>
        )
      }
      appName={
        onBrandClick ? (
          brandName
        ) : (
          <a href={homeHref} className="inline-flex items-center no-underline text-inherit">
            {brandName}
          </a>
        )
      }
      onBrandSelect={onBrandClick}
      brandLabel={onBrandClick ? "SEIHouse Font Lab home" : undefined}
      contextLabel={contextLabel}
      actions={
        <>
          {contextLabel ? (
            <span className="fl-mobile-context sm:hidden" aria-hidden="true">
              {contextLabel}
            </span>
          ) : null}
          {actions}
          {onToggleTheme ? (
            <SEIButton
              id="theme"
              variant="secondary"
              size="sm"
              aria-pressed={isDay}
              aria-label={isDay ? "Switch to Night mode" : "Switch to Day mode"}
              onClick={onToggleTheme}
              icon={isDay ? Moon : Sun}
              className="h-9 min-h-9 px-3 text-xs"
            >
              {isDay ? "Night" : "Day"}
            </SEIButton>
          ) : null}
        </>
      }
    />
  );
}

export interface FontLabBottomDockProps {
  activeNav: FontLabNavId;
  baseHref?: string;
  onSelectNav?: (nav: FontLabNavId) => void;
}

export function FontLabBottomDock({
  activeNav,
  baseHref = "./",
  onSelectNav,
}: FontLabBottomDockProps) {
  const normalizedBase = baseHref.endsWith("/") ? baseHref : `${baseHref}/`;

  const navigate = (id: string) => {
    const target = id as FontLabNavId;
    if (onSelectNav) {
      onSelectNav(target);
      return;
    }
    window.location.href = `${normalizedBase}index.html#${target}`;
  };

  const items: SEIBottomNavigationItem[] = [
    {
      id: "fonts",
      label: "Fonts",
      icon: <Type className="size-[18px]" />,
      active: activeNav === "fonts",
      onSelect: navigate,
    },
    {
      id: "lab",
      label: "Lab",
      icon: <FlaskConical className="size-[18px]" />,
      active: activeNav === "lab",
      onSelect: navigate,
    },
    {
      id: "download",
      label: "Download",
      icon: <Download className="size-[18px]" />,
      active: activeNav === "download",
      onSelect: navigate,
    },
  ];

  return (
    <SEIBottomNavigation
      aria-label="Primary"
      variant="dock"
      items={items}
      className={cn(
        "static px-0 pt-1.5",
        "pl-[calc(0.5rem+var(--sh-safe-left))] pr-[calc(0.5rem+var(--sh-safe-right))]",
        "pb-[calc(0.5rem+var(--sh-safe-bottom))]",
        "[&_[data-slot=bottom-nav-tabs]]:mx-auto [&_[data-slot=bottom-nav-tabs]]:w-full [&_[data-slot=bottom-nav-tabs]]:max-w-[26rem]",
      )}
    />
  );
}

export interface FontLabShellProps {
  activeNav: FontLabNavId;
  baseHref?: string;
  contextLabel?: string;
  backHref?: string;
  backLabel?: string;
  theme?: FontLabTheme;
  onToggleTheme?: () => void;
  onBrandClick?: () => void;
  onSelectNav?: (nav: FontLabNavId) => void;
  headerActions?: ReactNode;
  mainId?: string;
  mainRef?: Ref<HTMLElement>;
  mainClassName?: string;
  children: ReactNode;
}

/**
 * Viewport-locked Font Lab app shell built directly from @seihouse/ui:
 * - SEIAppShell locks the document to 100dvh with overflow: hidden.
 * - Row 1 holds SEIAppHeader with top/left/right safe-area insets.
 * - Row 2 holds <main> (minmax(0, 1fr), overflow-y: auto) — content never sits behind chrome.
 * - Row 3 holds SEIBottomNavigation (variant="dock") with bottom/left/right safe-area insets.
 */
export function FontLabShell({
  activeNav,
  baseHref = "./",
  contextLabel,
  backHref,
  backLabel,
  theme = "night",
  onToggleTheme,
  onBrandClick,
  onSelectNav,
  headerActions,
  mainId = "main",
  mainRef,
  mainClassName,
  children,
}: FontLabShellProps) {
  return (
    <SEIAppShell
      mainId={mainId}
      mainRef={mainRef}
      className="fl-app-shell h-dvh w-full overflow-hidden grid-rows-[auto_minmax(0,1fr)_auto]"
      mainClassName={cn(
        "fl-shell-main overscroll-y-contain",
        "pl-[var(--sh-safe-left)] pr-[var(--sh-safe-right)]",
        mainClassName,
      )}
      header={
        <FontLabHeaderBar
          baseHref={baseHref}
          contextLabel={contextLabel}
          backHref={backHref}
          backLabel={backLabel}
          onBrandClick={onBrandClick}
          theme={theme}
          onToggleTheme={onToggleTheme}
          actions={headerActions}
        />
      }
      footerClassName="fl-shell-footer border-t-0 bg-[var(--sh-page-background)]"
      footer={
        <FontLabBottomDock
          activeNav={activeNav}
          baseHref={baseHref}
          onSelectNav={onSelectNav}
        />
      }
    >
      {children}
    </SEIAppShell>
  );
}
