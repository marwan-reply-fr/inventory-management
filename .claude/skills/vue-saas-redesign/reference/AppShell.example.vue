<!--
  Reference implementation of a sidebar app shell. NOT part of the app build.
  Adapt it to the app's real App.vue: keep the app's existing imports, i18n
  calls, modals, and event wiring. Replace the placeholder brand and nav items.

  Requires the tokens from reference/tokens.css and vue-router 4.
-->
<template>
  <div class="app-shell" :class="{ 'sidebar-open': sidebarOpen }">
    <a class="skip-link" href="#main-content">Skip to content</a>

    <aside id="app-sidebar" class="sidebar" aria-label="Primary">
      <div class="sidebar-brand">
        <div class="brand-mark" aria-hidden="true">{{ brandName.charAt(0) }}</div>
        <div class="brand-text">
          <span class="brand-name">{{ brandName }}</span>
          <span class="brand-sub">{{ brandSubtitle }}</span>
        </div>
      </div>

      <nav class="sidebar-nav" aria-label="Main">
        <!--
          Exact items (the root route) must not stay active on every page, so they only
          get the active class on an exact match. Other items are active on partial matches
          too, which keeps parents highlighted on nested routes. vue-router sets
          aria-current="page" on exact matches automatically.
        -->
        <router-link
          v-for="item in navItems"
          :key="item.to"
          :to="item.to"
          class="nav-item"
          :active-class="item.exact ? '' : 'is-active'"
          exact-active-class="is-active"
        >
          <svg class="nav-icon" viewBox="0 0 24 24" aria-hidden="true">
            <path :d="item.icon" />
          </svg>
          <span class="nav-label">{{ item.label }}</span>
        </router-link>
      </nav>

      <div class="sidebar-footer">
        <!-- Move the language switcher and profile menu here from the old top bar. -->
      </div>
    </aside>

    <div class="sidebar-overlay" @click="closeSidebar"></div>

    <div class="app-main">
      <header class="topbar">
        <button
          type="button"
          class="menu-button"
          aria-controls="app-sidebar"
          :aria-expanded="sidebarOpen ? 'true' : 'false'"
          aria-label="Toggle navigation"
          @click="sidebarOpen = !sidebarOpen"
        >
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 6h16M4 12h16M4 18h16" /></svg>
        </button>
        <!-- Global page toolbar goes here, for example the app's existing filter bar. -->
      </header>

      <main id="main-content" class="content">
        <router-view />
      </main>
    </div>
  </div>
</template>

<script>
import { ref, watch } from 'vue'
import { useRoute } from 'vue-router'

export default {
  name: 'AppShell',
  setup() {
    const route = useRoute()
    const sidebarOpen = ref(false)

    // Placeholder content. Use the app's real labels (and its i18n t() calls if it has them).
    const brandName = 'Acme'
    const brandSubtitle = 'Operations'
    // Icon paths use a 24x24 stroke style. Swap for the app's own icon approach if it has one.
    const navItems = [
      { to: '/', label: 'Overview', exact: true, icon: 'M3 3h7v7H3zM14 3h7v7h-7zM14 14h7v7h-7zM3 14h7v7H3z' },
      { to: '/inventory', label: 'Inventory', icon: 'M21 8l-9-5-9 5v8l9 5 9-5zM3.3 7.5L12 12.5l8.7-5M12 22V12.5' },
      { to: '/orders', label: 'Orders', icon: 'M9 5h10M9 12h10M9 19h10M5 5h.01M5 12h.01M5 19h.01' },
      { to: '/reports', label: 'Reports', icon: 'M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8zM14 2v6h6' }
    ]

    const closeSidebar = () => { sidebarOpen.value = false }

    // On small screens the sidebar is a drawer, so close it after navigating.
    watch(() => route.path, closeSidebar)

    return { sidebarOpen, brandName, brandSubtitle, navItems, closeSidebar }
  }
}
</script>

<style>
/* Global (unscoped) so child views inherit the shell. Scope view-specific rules in each view. */
*, *::before, *::after { box-sizing: border-box; }

body {
  margin: 0;
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  background: var(--color-bg);
  color: var(--color-text);
  -webkit-font-smoothing: antialiased;
}

.skip-link {
  position: absolute;
  left: var(--space-4);
  top: -100px;
  background: var(--color-surface);
  padding: var(--space-2) var(--space-4);
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-md);
  z-index: var(--z-modal);
}
.skip-link:focus { top: var(--space-4); }

/* Two-column grid: fixed sidebar track, flexible content track. */
.app-shell {
  display: grid;
  grid-template-columns: var(--sidebar-width) minmax(0, 1fr);
  min-height: 100vh;
}

.sidebar {
  position: sticky;
  top: 0;
  align-self: start;      /* without this the sticky item stretches and cannot stick */
  height: 100vh;
  height: 100dvh;
  display: flex;
  flex-direction: column;
  background: var(--sidebar-bg);
  border-right: 1px solid var(--sidebar-border);
  padding: var(--space-4);
  gap: var(--space-4);
  overflow-y: auto;
  z-index: var(--z-sidebar);
}

.sidebar-brand {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding: var(--space-2) var(--space-2) var(--space-4);
  border-bottom: 1px solid var(--sidebar-border);
}
.brand-mark {
  width: 36px;
  height: 36px;
  flex: none;
  display: grid;
  place-items: center;
  border-radius: var(--radius-md);
  background: var(--color-primary);
  color: #fff;
  font-weight: 700;
}
.brand-text { display: flex; flex-direction: column; min-width: 0; }
.brand-name { font-weight: 700; color: var(--sidebar-text-strong); letter-spacing: -0.01em; }
.brand-sub { font-size: var(--text-xs); color: var(--color-text-muted); }

.sidebar-nav { display: flex; flex-direction: column; gap: var(--space-1); flex: 1; }

.nav-item {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding: var(--space-2) var(--space-3);
  border-radius: var(--radius-md);
  color: var(--sidebar-text);
  font-size: var(--text-sm);
  font-weight: 500;
  text-decoration: none;
  transition: background var(--transition), color var(--transition);
}
.nav-item:hover { background: var(--sidebar-item-hover-bg); color: var(--sidebar-text-strong); }
.nav-item.is-active { background: var(--sidebar-item-active-bg); color: var(--sidebar-item-active-text); }
.nav-item:focus-visible,
.menu-button:focus-visible { outline: 2px solid var(--color-primary); outline-offset: 2px; }

.nav-icon {
  width: 20px;
  height: 20px;
  flex: none;
  fill: none;
  stroke: currentColor;
  stroke-width: 1.75;
  stroke-linecap: round;
  stroke-linejoin: round;
}
.nav-label { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

.sidebar-footer {
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
  padding-top: var(--space-4);
  border-top: 1px solid var(--sidebar-border);
}
.sidebar-footer:empty { display: none; }

.app-main { min-width: 0; display: flex; flex-direction: column; }  /* min-width: 0 stops wide tables forcing page overflow */

.topbar {
  display: flex;
  align-items: center;
  gap: var(--space-4);
  padding: var(--space-3) var(--space-6);
}
.topbar:empty { display: none; }
.menu-button {
  display: none;
  width: 40px;
  height: 40px;
  place-items: center;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  background: var(--color-surface);
  cursor: pointer;
}
.menu-button svg { width: 20px; height: 20px; fill: none; stroke: currentColor; stroke-width: 2; stroke-linecap: round; }

.content {
  flex: 1;
  width: 100%;
  max-width: 1400px;
  padding: var(--space-6) var(--space-8) var(--space-12);
}

.sidebar-overlay { display: none; }

/* Tablet and below: the sidebar becomes an off-canvas drawer. */
@media (max-width: 1024px) {
  .app-shell { grid-template-columns: minmax(0, 1fr); }
  .sidebar {
    position: fixed;
    inset: 0 auto 0 0;
    width: var(--sidebar-width);
    transform: translateX(-100%);
    transition: transform var(--transition);
    box-shadow: var(--shadow-lg);
  }
  .sidebar-open .sidebar { transform: translateX(0); }
  .sidebar-open .sidebar-overlay {
    display: block;
    position: fixed;
    inset: 0;
    background: rgba(15, 23, 42, 0.4);
    z-index: var(--z-overlay);
  }
  .menu-button { display: grid; }
  .topbar:empty { display: flex; }   /* keep the menu button visible even with no toolbar content */
  .content { padding: var(--space-4); }
}
</style>
