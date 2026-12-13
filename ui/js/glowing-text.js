/* Lightweight character glow reveal for the static landing pages. */
(() => {
  if (window.YMGlowingText) return;

  const styles = document.createElement('style');
  styles.textContent = `
    .ym-glow-word{display:inline-block;white-space:nowrap}
    .ym-glow-char{display:inline-block;opacity:0;animation:ym-glow-reveal .55s ease-out var(--ym-glow-delay) both}
    @keyframes ym-glow-reveal{
      0%{opacity:0;text-shadow:none}
      48%{opacity:1;text-shadow:0 0 8px currentColor,0 0 22px currentColor,0 0 36px color-mix(in srgb,currentColor 55%,transparent)}
      100%{opacity:.96;text-shadow:none}
    }
    @media(prefers-reduced-motion:reduce){.ym-glow-char{opacity:.96;animation:none;text-shadow:none}}
  `;
  document.head.appendChild(styles);

  function wrapText(element, stagger, startDelay) {
    const walker = document.createTreeWalker(element, NodeFilter.SHOW_TEXT);
    const textNodes = [];
    while (walker.nextNode()) textNodes.push(walker.currentNode);
    let charIndex = 0;
    let lastCharacter = null;
    textNodes.forEach((textNode) => {
      const value = textNode.nodeValue || '';
      const parts = value.match(/\s+|\S+/g) || [];
      const fragment = document.createDocumentFragment();
      parts.forEach((part) => {
        if (/^\s+$/.test(part)) {
          fragment.appendChild(document.createTextNode(part));
          return;
        }
        const word = document.createElement('span');
        word.className = 'ym-glow-word';
        Array.from(part).forEach((character) => {
          const letter = document.createElement('span');
          letter.className = 'ym-glow-char';
          letter.setAttribute('aria-hidden', 'true');
          letter.style.setProperty('--ym-glow-delay', `${startDelay + charIndex * stagger}s`);
          letter.textContent = character;
          word.appendChild(letter);
          lastCharacter = letter;
          charIndex += 1;
        });
        fragment.appendChild(word);
      });
      textNode.parentNode.replaceChild(fragment, textNode);
    });
    element.setAttribute('aria-label', element.textContent.trim());
    element.classList.add('ym-glow-ready');
    return lastCharacter;
  }

  function animate(element, options = {}) {
    if (!element) return 0;
    if (element.dataset.ymGlowAnimated) return Number(element.dataset.ymGlowDuration) || 0;
    const stagger = Math.max(0.01, Number(options.characterStagger) || 0.025);
    const startDelay = options.startDelay == null ? 0.18 : Math.max(0, Number(options.startDelay) || 0);
    const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const characterCount = Array.from(element.textContent || '').filter((character) => !/\s/.test(character)).length;
    const duration = reducedMotion ? 0 : startDelay + Math.max(0, characterCount - 1) * stagger + 0.55;
    element.dataset.ymGlowAnimated = 'true';
    element.dataset.ymGlowDuration = String(duration);
    const lastCharacter = wrapText(element, reducedMotion ? 0 : stagger, startDelay);
    if (typeof options.onComplete === 'function') {
      if (reducedMotion || !lastCharacter) options.onComplete();
      else lastCharacter.addEventListener('animationend', options.onComplete, { once: true });
    }
    return duration;
  }

  function observe(selector, options = {}) {
    const elements = document.querySelectorAll(selector);
    const stagger = Math.max(0.01, Number(options.characterStagger) || 0.025);
    const startDelay = options.startDelay == null ? 0.18 : Math.max(0, Number(options.startDelay) || 0);
    const root = typeof options.root === 'string' ? document.querySelector(options.root) : (options.root || null);
    const animate = (element) => {
      animateText(element, stagger, startDelay);
    };

    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches || !('IntersectionObserver' in window)) {
      elements.forEach(animate);
      return;
    }
    const observer = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        animate(entry.target);
        observer.unobserve(entry.target);
      });
    }, { root, threshold: 0.35 });
    elements.forEach((element) => observer.observe(element));
  }

  function animateText(element, stagger, startDelay) {
    if (!element || element.dataset.ymGlowAnimated) return;
    element.dataset.ymGlowAnimated = 'true';
    wrapText(element, window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : stagger, startDelay);
  }

  window.YMGlowingText = { observe, animate };
})();
