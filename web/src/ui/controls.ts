import { h } from "./dom";

export interface DropdownOption<T extends string> {
  readonly value: T;
  readonly label: string;
  readonly badge?: string;
}

export interface DropdownController<T extends string> {
  readonly root: HTMLElement;
  readonly trigger: HTMLButtonElement;
  getValue(): T;
  setValue(value: T): void;
  close(): void;
}

const openClosers = new Set<() => void>();

function closeOtherDropdowns(except?: () => void): void {
  for (const fn of openClosers) {
    if (fn !== except) fn();
  }
}

function makeChevron(): SVGSVGElement {
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("width", "16");
  svg.setAttribute("height", "16");
  svg.setAttribute("fill", "none");
  svg.setAttribute("stroke", "currentColor");
  svg.setAttribute("stroke-width", "2");
  svg.setAttribute("stroke-linecap", "round");
  svg.setAttribute("stroke-linejoin", "round");
  svg.setAttribute("aria-hidden", "true");
  svg.classList.add("dropdown__chevron");
  const path = document.createElementNS(ns, "path");
  path.setAttribute("d", "M6 9l6 6 6-6");
  svg.append(path);
  return svg;
}

function makeCheckmark(): SVGSVGElement {
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("width", "14");
  svg.setAttribute("height", "14");
  svg.setAttribute("fill", "none");
  svg.setAttribute("stroke", "currentColor");
  svg.setAttribute("stroke-width", "2.4");
  svg.setAttribute("stroke-linecap", "round");
  svg.setAttribute("stroke-linejoin", "round");
  svg.setAttribute("aria-hidden", "true");
  svg.classList.add("dropdown__check");
  const path = document.createElementNS(ns, "path");
  path.setAttribute("d", "M20 6L9 17l-5-5");
  svg.append(path);
  return svg;
}

export function createDropdown<T extends string>(opts: {
  id: string;
  labelId: string;
  options: readonly DropdownOption<T>[];
  initialValue: T;
  onChange: (value: T) => void;
}): DropdownController<T> {
  let current = opts.initialValue;
  let open = false;
  let focusedIndex = Math.max(
    0,
    opts.options.findIndex((o) => o.value === current),
  );

  const menuId = `${opts.id}-listbox`;
  const triggerLabel = h("span", { class: "dropdown__value" });
  const triggerBadge = h("span", { class: "dropdown__badge" });
  const trigger = h(
    "button",
    {
      type: "button",
      id: opts.id,
      class: "dropdown__trigger",
      role: "combobox",
      "aria-haspopup": "listbox",
      "aria-expanded": "false",
      "aria-controls": menuId,
      "aria-labelledby": `${opts.labelId} ${opts.id}`,
    },
    h("span", { class: "dropdown__text" }, triggerLabel, triggerBadge),
    makeChevron(),
  );

  const menu = h("ul", {
    id: menuId,
    class: "dropdown__menu",
    role: "listbox",
    "aria-labelledby": opts.labelId,
    tabindex: "-1",
  });
  menu.hidden = true;

  const optionEls: HTMLLIElement[] = opts.options.map((opt, index) => {
    const check = makeCheckmark();
    const labelSpan = h("span", { class: "dropdown__opt-label" }, opt.label);
    const children: Node[] = [check, labelSpan];
    if (opt.badge) {
      children.push(h("span", { class: "dropdown__opt-badge" }, opt.badge));
    }
    const li = h(
      "li",
      {
        id: `${opts.id}-opt-${index}`,
        class: "dropdown__option",
        role: "option",
        "data-value": opt.value,
        "aria-selected": opt.value === current ? "true" : "false",
      },
      ...children,
    );
    li.addEventListener("pointerenter", () => {
      setFocused(index);
    });
    li.addEventListener("click", (event) => {
      event.stopPropagation();
      selectValue(opt.value, true);
      close();
      trigger.focus();
    });
    menu.append(li);
    return li;
  });

  const root = h("div", { class: "dropdown" }, trigger, menu);

  const syncDisplay = (): void => {
    const selected = opts.options.find((o) => o.value === current) ?? opts.options[0]!;
    triggerLabel.textContent = selected.label;
    if (selected.badge) {
      triggerBadge.textContent = selected.badge;
      triggerBadge.hidden = false;
    } else {
      triggerBadge.textContent = "";
      triggerBadge.hidden = true;
    }
    optionEls.forEach((li, idx) => {
      const isSelected = opts.options[idx]?.value === current;
      li.setAttribute("aria-selected", isSelected ? "true" : "false");
      li.classList.toggle("is-selected", isSelected);
    });
  };

  const setFocused = (idx: number): void => {
    const clamped = (idx + opts.options.length) % opts.options.length;
    focusedIndex = clamped;
    optionEls.forEach((li, i) => li.classList.toggle("is-focused", i === clamped));
    const activeEl = optionEls[clamped];
    if (activeEl) {
      trigger.setAttribute("aria-activedescendant", activeEl.id);
    }
  };

  const close = (): void => {
    if (!open) return;
    open = false;
    menu.hidden = true;
    root.classList.remove("is-open");
    trigger.setAttribute("aria-expanded", "false");
    trigger.removeAttribute("aria-activedescendant");
  };

  const openMenu = (): void => {
    if (open) return;
    closeOtherDropdowns(close);
    open = true;
    menu.hidden = false;
    root.classList.add("is-open");
    trigger.setAttribute("aria-expanded", "true");
    const selIdx = Math.max(
      0,
      opts.options.findIndex((o) => o.value === current),
    );
    setFocused(selIdx);
  };

  const selectValue = (value: T, emit: boolean): void => {
    const changed = value !== current;
    current = value;
    syncDisplay();
    if (emit && changed) {
      opts.onChange(value);
    }
  };

  openClosers.add(close);

  trigger.addEventListener("click", (event) => {
    event.stopPropagation();
    if (open) close();
    else openMenu();
  });

  trigger.addEventListener("keydown", (event) => {
    switch (event.key) {
      case "ArrowDown":
        event.preventDefault();
        if (!open) openMenu();
        else setFocused(focusedIndex + 1);
        break;
      case "ArrowUp":
        event.preventDefault();
        if (!open) openMenu();
        else setFocused(focusedIndex - 1);
        break;
      case "Home":
        if (open) {
          event.preventDefault();
          setFocused(0);
        }
        break;
      case "End":
        if (open) {
          event.preventDefault();
          setFocused(opts.options.length - 1);
        }
        break;
      case "Enter":
      case " ":
        event.preventDefault();
        if (!open) {
          openMenu();
        } else {
          const picked = opts.options[focusedIndex];
          if (picked) selectValue(picked.value, true);
          close();
        }
        break;
      case "Escape":
        if (open) {
          event.preventDefault();
          close();
        }
        break;
      case "Tab":
        close();
        break;
      default:
        break;
    }
  });

  document.addEventListener("pointerdown", (event) => {
    if (open && !root.contains(event.target as Node)) {
      close();
    }
  });

  syncDisplay();

  return {
    root,
    trigger,
    getValue: () => current,
    setValue: (v: T) => selectValue(v, false),
    close,
  };
}

export interface SwitchController {
  readonly button: HTMLButtonElement;
  isChecked(): boolean;
  setChecked(checked: boolean): void;
}

export function createSwitch(opts: {
  id: string;
  label: string;
  initialChecked: boolean;
  onChange: (checked: boolean) => void;
}): SwitchController {
  let checked = opts.initialChecked;

  const button = h(
    "button",
    {
      type: "button",
      id: opts.id,
      class: "switch",
      role: "switch",
      "aria-checked": checked ? "true" : "false",
    },
    h("span", { class: "switch__track", "aria-hidden": "true" }, h("span", { class: "switch__thumb" })),
    h("span", { class: "switch__label" }, opts.label),
  );

  const sync = (): void => {
    button.setAttribute("aria-checked", checked ? "true" : "false");
    button.classList.toggle("is-checked", checked);
  };

  button.addEventListener("click", () => {
    checked = !checked;
    sync();
    opts.onChange(checked);
  });

  sync();

  return {
    button,
    isChecked: () => checked,
    setChecked: (next: boolean) => {
      checked = next;
      sync();
    },
  };
}
