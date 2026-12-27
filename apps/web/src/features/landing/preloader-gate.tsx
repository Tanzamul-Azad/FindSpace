/** Same geometry as public/icons/findspace-icon.svg, split for the first paint. */
export function PreloaderGate() {
  return (
    <div className="preloader" aria-hidden="true">
      <svg viewBox="-30.5 -30 108 108" focusable="false">
        <defs>
          <linearGradient id="pl-eaves">
            <stop stopColor="#223753" />
            <stop offset=".5" stopColor="#235292" />
            <stop offset="1" stopColor="#2770CF" />
          </linearGradient>
          <radialGradient id="pl-shade">
            <stop stopColor="#101926" stopOpacity=".26" />
            <stop offset="1" stopColor="#101926" stopOpacity="0" />
          </radialGradient>
        </defs>
        <ellipse cx="12" cy="70.6" rx="32" ry="2.5" fill="url(#pl-shade)" />
        <ellipse cx="9" cy="70" rx="16" ry="1" fill="url(#pl-shade)" />
        <path fill="#101926" d="M14.8 0H51V12H18V30H45V41.5H18V70H14.8Z" />
        <path
          fill="#263649"
          fillRule="evenodd"
          d="M0 70V7L15 0V70Z M4 14l7.6 -2.8v8.5l-7.6 2.8Z M4 27.7l7.6 -2.8v8.5l-7.6 2.8Z M4 41.4l7.6 -2.8v8.5l-7.6 2.8Z M4 55.1l7.6 -2.8v8.5l-7.6 2.8Z"
        />
        <path
          className="pl-roof"
          fill="url(#pl-eaves)"
          d="M-17.7599 -10L22 -21.7Q23.5 -22.3 25 -21.7L42 -16.7V-23H48.18034V-14.88L64.7599 -10V-6.2L23.5 -15.6L-17.7599 -6.2Z"
        />
        <path fill="#080D15" d="M23 16H33V26H23Z" />
        <path className="pl-light" fill="#2178DC" d="M23 16H33V26H23Z" />
      </svg>
    </div>
  );
}
