// Locally drawn sprite for 0DayNews.
document.body.insertAdjacentHTML('afterbegin', `<svg width="0" height="0" aria-hidden="true" style="position:absolute">
  <defs>
    <!-- Derive the alpha silhouette of the local monochrome mark on white. -->
    <filter id="mono-ink" color-interpolation-filters="sRGB">
      <feColorMatrix type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  -.213 -.715 -.072 1 0"/>
    </filter>
  </defs>
  <symbol id="i-read-filled" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9.25"/><path d="m7.5 12 3 3 6-6" fill="none" stroke="var(--read-cut,currentColor)" stroke-width="2"/></symbol>
  <symbol id="i-unread-filled" viewBox="0 0 24 24"><rect x="2" y="4.5" width="20" height="15" rx="3"/><path d="m3.3 6.5 8.7 6.7 8.7-6.7" fill="none" stroke="var(--read-cut,currentColor)" stroke-width="1.8"/></symbol>
  <symbol id="i-cve-mark" viewBox="0 0 128 38">
    <path d="M44 1H21C9 1 1 9 1 19s8 18 20 18h20l6-8H22c-7 0-11-4-11-10s4-10 11-10h18V5h4zM41 9h11l12 18L83 1h44l-6 8H89L70 35q-6 6-12 0zM91 15h34l-5 7h-19v7h26l-6 8H91z"/>
    <path d="M44 5h4v4h-4zM48 1h4v4h-4zM56 1h4v4h-4z"/>
  </symbol>
  <symbol id="i-widen" viewBox="0 0 24 24"><path d="M2 5v14M22 5v14M5 12h14M9 8l-4 4 4 4M15 8l4 4-4 4"/></symbol>
  <symbol id="i-narrow" viewBox="0 0 24 24"><path d="M9 5v14M15 5v14M2 9l4 3-4 3M22 9l-4 3 4 3"/></symbol>
  <symbol id="i-info" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 7.5v.5"/></symbol>
  <symbol id="i-cerca" viewBox="0 0 24 24"><circle cx="11" cy="11" r="6.5"/><path d="m20 20-4.2-4.2"/></symbol>
  <symbol id="i-chiudi" viewBox="0 0 24 24"><path d="M18 6 6 18M6 6l12 12"/></symbol>
  <symbol id="i-cuore" viewBox="0 0 24 24"><path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z"/></symbol>
  <symbol id="i-down" viewBox="0 0 24 24"><path d="m6 9 6 6 6-6"/></symbol>
  <symbol id="i-link" viewBox="0 0 24 24"><path d="M6 18 18 6M6 6h12v12"/></symbol>
  <symbol id="i-story" viewBox="0 0 24 24"><path d="m2 7 10-5 10 5-10 5ZM2 12l10 5 10-5M2 17l10 5 10-5"/></symbol>
  <symbol id="i-share-nodes" viewBox="0 0 24 24"><circle cx="6" cy="12" r="2.5"/><circle cx="18" cy="5" r="2.5"/><circle cx="18" cy="19" r="2.5"/><path d="m8.2 10.7 7.6-4.4m-7.6 7 7.6 4.4"/></symbol>
  <symbol id="i-mail" viewBox="0 0 24 24"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="m4 7 8 6 8-6"/></symbol>
  <symbol id="i-breach-identify" viewBox="0 0 24 24"><circle cx="10.5" cy="10.5" r="6.8"/><path d="m15.4 15.4 4.7 4.7M7.4 10.1a3.1 3.1 0 1 1 6.2 0c0 1.3-.2 2.3-.6 3.3m-4.1.1c.3-.8.5-2 .5-3.1a1.1 1.1 0 1 1 2.2 0c0 1.5-.3 2.9-.8 4"/></symbol>
  <symbol id="i-recovery" viewBox="0 0 24 24"><path d="M3 11a9 9 0 1 1 2.3 6M3 6v5h5m4-4v5l3 2"/></symbol>
  <symbol id="i-terminal-outline" viewBox="0 0 24 24"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="m7 9 3 3-3 3m6 0h4"/></symbol>
  <symbol id="i-cal" viewBox="0 0 24 24"><rect x="3" y="5" width="18" height="16" rx="2"/><path d="M7.5 3V7M16.5 3V7M3 10H21"/></symbol>
  <symbol id="i-archive-outline" viewBox="0 0 24 24"><rect x="3" y="4" width="18" height="5" rx="1"/><path d="M5 9v9a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V9m-9 4h4"/></symbol>
  <symbol id="i-archived-filled" viewBox="0 0 24 24"><path d="M3.5 8h17v11a1.5 1.5 0 0 1-1.5 1.5H5A1.5 1.5 0 0 1 3.5 19Z"/><rect x="2" y="3.5" width="20" height="5" rx="1.25"/><path d="M3.7 8.5h16.6M9 13h6" fill="none" stroke="var(--read-cut,currentColor)" stroke-width="2"/></symbol>
  <symbol id="i-breaking-outline" viewBox="0 0 24 24"><path d="M3 9h5l9-5v15l-9-5H3zM8 9v5m-3 0 1.5 6H10l-1.6-5.7M20 9a4 4 0 0 1 0 5"/></symbol>
  <symbol id="i-discard-outline" viewBox="0 0 24 24"><path d="M3 6h18M9 6V3h6v3M5 6l1 13a2 2 0 0 0 2 2h8a2 2 0 0 0 2-2l1-13M10 10v7m4-7v7"/></symbol>
  <symbol id="i-advisory-outline" viewBox="0 0 24 24"><path d="M12 2.5 20.5 6v5c0 5.1-3.8 8.5-8.5 10.5C7.3 19.5 3.5 16.1 3.5 11V6zM12 8v4.5m0 3v.2"/></symbol>
  <symbol id="i-calendar-outline" viewBox="0 0 24 24"><rect x="3" y="5" width="18" height="16" rx="2"/><path d="M7 3v4m10-4v4M3 10h18m-14 4h2m4 0h2m-8 3h2"/></symbol>
  <symbol id="i-moon" viewBox="0 0 24 24"><path d="M21 13.9A9.2 9.2 0 1 1 10.1 3a7.9 7.9 0 0 0 10.9 10.9Z"/><path fill="currentColor" stroke="none" d="M17.4 2.2c.55 2.95 1.1 3.5 4 4-2.9.55-3.45 1.1-4 4-.5-2.9-1.05-3.45-4-4 2.95-.5 3.5-1.05 4-4Z"/></symbol>
  <symbol id="i-sun" viewBox="0 0 24 24"><circle cx="12" cy="12" r="4.65"/><path d="M12 1.7v2.55M12 19.75v2.55M1.7 12h2.55M19.75 12h2.55M4.72 4.72l1.8 1.8m10.96 10.96 1.8 1.8m0-14.56-1.8 1.8M6.52 17.48l-1.8 1.8"/></symbol>
  <symbol id="i-ricerca" viewBox="0 0 24 24"><path d="M10 2v7.53a2 2 0 0 1-.21.9L4.72 20.55A1 1 0 0 0 5.62 22h12.76a1 1 0 0 0 .9-1.45l-5.07-10.12a2 2 0 0 1-.21-.9V2"/><path d="M8.5 2h7"/><path d="M7 16h10"/></symbol>
  <symbol id="i-difesa" viewBox="0 0 24 24"><path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/><path d="m9 12 2 2 4-4"/></symbol>
  <symbol id="i-story-shield" viewBox="0 0 24 24"><path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/></symbol>
  <symbol id="i-reproduce-preview-emblem" viewBox="0 0 24 24"><path d="M15 5 10 3 3 6v5c0 4 3 7 7 9l3-2m-1-6 6-7 3-1-1 4-6 6m-4-4 6 6m-3-3-4 4"/></symbol>
  <symbol id="i-poc-preview-emblem" viewBox="0 0 15 18"><path d="M9.6.7 2.3 10h4l-1.6 7.3 8-10h-4L9.6.7Z"/></symbol>
  <symbol id="i-red-preview-emblem" viewBox="0 0 24 24"><path d="M8 13 17 4l4-1-1 4-9 9M5 11l8 8m-4-4-5 5m-1-1 2 2"/></symbol>
  <symbol id="i-cloud" viewBox="0 0 24 24"><path d="M17.5 19a4.5 4.5 0 0 0 .5-8.97A7 7 0 0 0 5.06 9.6 5.5 5.5 0 0 0 6.5 19z"/></symbol>
  <symbol id="i-identita" viewBox="0 0 24 24"><circle cx="8" cy="15" r="4"/><path d="m11 12 8-8M16 7l3 3M18 5l2 2"/></symbol>
  <symbol id="i-mobile" viewBox="0 0 24 24"><rect x="7" y="2.5" width="10" height="19" rx="2"/><path d="M10.5 5h3M11 18.5h2"/></symbol>
  <symbol id="i-webapp" viewBox="0 0 24 24"><rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 9h18M8 13l2 2-2 2m4-3h4"/></symbol>
  <symbol id="i-redteam" viewBox="0 0 24 24"><circle cx="12" cy="12" r="7"/><circle cx="12" cy="12" r="2"/><path d="M12 2v4m0 12v4M2 12h4m12 0h4"/></symbol>
  <symbol id="i-ai" viewBox="0 0 24 24"><path d="m11 3 1.8 5.2L18 10l-5.2 1.8L11 17l-1.8-5.2L4 10l5.2-1.8ZM19 15l.9 2.1L22 18l-2.1.9L19 21l-.9-2.1L16 18l2.1-.9Z"/></symbol>
  <symbol id="i-network" viewBox="0 0 24 24"><circle cx="5" cy="12" r="2"/><circle cx="19" cy="6" r="2"/><circle cx="19" cy="18" r="2"/><path d="m7 11.2 10-4.2M7 12.8l10 4.2"/></symbol>
  <symbol id="i-supply" viewBox="0 0 24 24"><path d="m12 3 8 4.5v9L12 21l-8-4.5v-9ZM4 7.5l8 4.5 8-4.5M12 12v9"/></symbol>
  <symbol id="i-crypto" viewBox="0 0 24 24"><rect x="5" y="10" width="14" height="10" rx="2"/><path d="M8 10V7a4 4 0 0 1 8 0v3M12 14v3"/></symbol>
  <symbol id="i-policy" viewBox="0 0 24 24"><path d="M12 3v18M7 21h10"/><path d="M3 7h2c2 0 5-1 7-2 2 1 5 2 7 2h2"/><path d="m2 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1z"/><path d="m16 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1z"/></symbol>
  <symbol id="i-filter-bolt" viewBox="0 0 24 24"><path d="M14 2 4 14h7l-1 8 10-12h-7z"/></symbol>
  <symbol id="i-broken-wall" viewBox="0 0 24 24"><path d="M1.5 3.5h11l-5 9h4l-3.5 8h-6.5zM22.5 20.5h-10l4.5-11h-4l4-6h5.5zM1.5 9.5h7.6m-7.6 5.3h9M6.5 3.5v6M17 9.5h5.5m-8 5.3h8M18 14.8v5.7"/></symbol>
  <symbol id="i-feed" viewBox="0 0 24 24"><path d="M1 5h4m2 0h16M1 12h4m2 0h16M1 19h4m2 0h16"/></symbol>
  <symbol id="i-funnel" viewBox="0 0 24 24"><path d="M3 5h18l-7 8v5l-4 2v-7L3 5Z"/></symbol>
  <symbol id="i-broom" viewBox="0 0 24 24"><path d="m14 10 5-7m-9 6 6 4-2.5 5.5C11 21 6 21 3 20c1.6-2.5 1.6-4.5 2.8-6.7L10 9Zm-.5 6-2 4m5-2-1.6 3"/></symbol>
  <symbol id="i-filtri" viewBox="0 0 24 24"><path d="M1 6h12m6 0h4M1 18h6m6 0h10"/><circle cx="16" cy="6" r="3"/><circle cx="10" cy="18" r="3"/></symbol>
  <symbol id="i-vulnerabilita" viewBox="0 0 24 24"><ellipse cx="12" cy="13" rx="7" ry="8"/><path d="M9 5 7 2m8 3 2-3M5 10 2 7V6m3 8H1m5 3-3 3v1m16-11 3-3V6m-3 8h4m-5 3 3 3v1"/></symbol>
  <symbol id="i-malware" viewBox="0 0 24 24"><path d="M2.5 21V11a9.5 9.5 0 0 1 19 0v10q0 2-2 1l-2.7-2-2.4 2-2.4-2-2.4 2-2.4-2-2.7 2q-2 1-2-1Z"/><circle cx="8.5" cy="11" r="1.25"/><circle cx="15.5" cy="11" r="1.25"/></symbol>
  <symbol id="i-breach" viewBox="0 0 24 24"><ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5v14c0 4 18 4 18 0V5M3 12q4 4 13 2m5-5-5 5 3-.5-3 4"/></symbol>
  <symbol id="i-ot" viewBox="0 0 24 24"><rect x="5" y="5" width="14" height="14" rx="2"/><path d="M8 1v4m4-4v4m4-4v4M8 19v4m4-4v4m4-4v4M1 8h4m-4 4h4m-4 4h4M19 8h4m-4 4h4m-4 4h4M9 9h6v6H9z"/></symbol>
  <symbol id="i-altro" viewBox="0 0 24 24"><path d="M12 2 17 10H7Z"/><rect x="3" y="13.5" width="7.5" height="7.5" rx="1.5"/><circle cx="17.5" cy="17.25" r="3.75"/></symbol>
  <symbol id="i-check" viewBox="0 0 24 24"><path d="m3 12 6 6L21 5"/></symbol>
  <symbol id="i-save" viewBox="0 0 24 24"><path d="M6 3h12v18l-6-4-6 4z"/></symbol>
  <symbol id="i-wrench" viewBox="0 0 24 24"><path d="M21 7a6 6 0 0 1-8 7l-8 8-3-3 8-8a6 6 0 0 1 7-8l-4 4 4 4z"/></symbol>
  <symbol id="i-politica" viewBox="0 0 24 24"><path d="M1 8h22L12 2zM4 9v12m5-12v12m6-12v12m5-12v12M1 22h22"/></symbol>
  <symbol id="i-economia" viewBox="0 0 24 24"><path d="m1 19 8-8 5 5 9-10m-6 0h6v6"/></symbol>
  <symbol id="i-cronaca" viewBox="0 0 24 24"><rect x="1" y="3" width="22" height="18" rx="2"/><path d="M5 7h6v7H5zM14 7h5m-5 4h5M5 17h14"/></symbol>
  <symbol id="i-esteri" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10.5"/><ellipse cx="12" cy="12" rx="5" ry="10.5"/><path d="M3 6q9 4 18 0M3 18q9-4 18 0M2 12h20"/></symbol>
  <symbol id="i-cultura" viewBox="0 0 24 24"><path d="M1 4q6-3 11 1 5-4 11-1v16q-6-3-11 1-5-4-11-1zM12 5v16"/></symbol>
  <symbol id="i-ambiente" viewBox="0 0 24 24"><path d="M5 19C0 7 11 6 20 2q4 19-15 17zm-3 3L15 10"/></symbol>
  <symbol id="i-sport" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10.5"/><path d="M2 12h20M12 2v20M5 5q7 7 0 14M19 5q-7 7 0 14"/></symbol>
</svg>`);

