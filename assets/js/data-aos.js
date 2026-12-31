(function () {
  "use strict";

  var root = document.documentElement;
  var scope = document.querySelector("main") || document.body;
  var reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)");

  if (!scope || !("IntersectionObserver" in window) || reduceMotion.matches) return;

  var config = {
    duration: 650,
    easing: "cubic-bezier(0.215, 0.61, 0.355, 1)",
    once: true,
    offset: 80
  };

  var autoSelectors = [
    ".rs-prose > h2",
    ".rs-prose > h2 + p",
    ".rs-prose > h3",
    ".rs-prose > h3 + p",
    ".rs-prose > figure",
    ".rs-prose > blockquote",
    ".rs-prose > table",
    ".rs-prose > ul",
    ".rs-prose > ol",
    ".rs-faq-item",
    ".rs-term-card",
    ".rs-pagination",
    ".rs-empty-state",
    ".rs-card-grid > *",
    ".rs-term-grid > *",
    ".rs-faq > *",
    ".rs-method-points > *",
    ".rs-post-navigation-grid > *"
  ].join(", ");

  var staggerGroups = [
    ".rs-card-grid",
    ".rs-term-grid",
    ".rs-faq",
    ".rs-method-points",
    ".rs-post-navigation-grid"
  ].join(", ");

  var observed = new WeakSet();
  var mutationQueued = false;

  root.style.setProperty("--rs-aos-duration", config.duration + "ms");
  root.style.setProperty("--rs-aos-ease", config.easing);

  var observer = new IntersectionObserver(
    function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;

        var element = entry.target;
        if (!element.classList.contains("aos-animate")) {
          element.classList.add("aos-animate");
          if (config.once) observer.unobserve(element);
        }
      });
    },
    {
      rootMargin: "0px 0px -" + config.offset + "px 0px",
      threshold: 0
    }
  );

  function canAnimate(element) {
    if (!element || element.nodeType !== 1 || element.hidden) return false;
    if (element.closest(".rs-header-shell, .rs-footer, .rs-contact-dock")) return false;
    if (element.closest("[hidden], [inert], [aria-hidden='true']")) return false;
    return true;
  }

  function getDelay(element) {
    var value = Number(element.getAttribute("data-aos-delay"));
    return Number.isFinite(value) && value >= 0 ? Math.min(value, 1000) : 0;
  }

  function getAutoVariant(element) {
    if (element.matches(".rs-card, .rs-term-card, .rs-card-grid > *, .rs-term-grid > *")) {
      return "zoom-in";
    }
    return "fade-up";
  }

  function getAutoDelay(element) {
    var parent = element.parentElement;
    if (!parent || !parent.matches(staggerGroups)) return 0;

    var siblings = Array.prototype.filter.call(parent.children, function (child) {
      return child.nodeType === 1 && !child.hidden;
    });
    var index = siblings.indexOf(element);

    return index >= 0 ? (index % 4) * 200 : 0;
  }

  function decorateElements(elements) {
    Array.prototype.forEach.call(elements, function (element) {
      if (!canAnimate(element)) return;
      if (element.hasAttribute("data-aos") || element.closest("[data-aos]")) return;

      var delay = getAutoDelay(element);
      element.setAttribute("data-aos", getAutoVariant(element));
      element.setAttribute("data-aos-auto", "");
      if (delay) element.setAttribute("data-aos-delay", String(delay));
    });
  }

  function decorate(scopeNode) {
    if (!scopeNode) return;

    var elements = Array.prototype.slice.call(scopeNode.querySelectorAll(autoSelectors));
    if (scopeNode.nodeType === 1 && scopeNode.matches(autoSelectors)) {
      elements.unshift(scopeNode);
    }
    decorateElements(elements);
  }

  function observeElement(element) {
    if (!canAnimate(element) || observed.has(element)) return;

    observed.add(element);
    element.style.setProperty("--rs-aos-delay", getDelay(element) + "ms");
    observer.observe(element);
  }

  function observeScope(scopeNode) {
    if (!scopeNode) return;

    if (scopeNode.nodeType === 1 && scopeNode.hasAttribute("data-aos")) {
      observeElement(scopeNode);
    }
    Array.prototype.forEach.call(scopeNode.querySelectorAll("[data-aos]"), observeElement);
  }

  decorate(scope);

  var initialElements = scope.querySelectorAll("[data-aos]");
  if (!initialElements.length) return;

  root.classList.add("rs-aos-ready");
  Array.prototype.forEach.call(initialElements, observeElement);

  if ("MutationObserver" in window) {
    var mutationObserver = new MutationObserver(function () {
      if (mutationQueued) return;
      mutationQueued = true;

      window.requestAnimationFrame(function () {
        mutationQueued = false;
        decorate(scope);
        observeScope(scope);
      });
    });

    mutationObserver.observe(scope, {
      childList: true,
      subtree: true
    });
  }
})();
