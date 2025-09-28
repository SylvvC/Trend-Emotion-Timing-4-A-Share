import React from 'react';

type IconLibrary = 'fa' | 'material' | 'custom';

interface IconProps {
  // For Font Awesome: e.g. 'fa-solid fa-chart-line'
  // For Material Icons: pass the ligature name via `name` and set library='material'
  // For custom sprite: pass symbol id with library='custom'
  name: string;
  className?: string;
  title?: string;
  library?: IconLibrary;
}

export function Icon({ name, className = '', title, library = 'fa' }: IconProps) {
  if (library === 'fa') {
    return <i className={`${name} ${className}`} aria-hidden={title ? undefined : true} title={title} />;
  }
  if (library === 'material') {
    // Use outlined set by default
    return (
      <span className={`material-icons-outlined ${className}`} aria-hidden={title ? undefined : true} title={title}>
        {name}
      </span>
    );
  }
  return (
    <svg className={className} aria-hidden={title ? undefined : true} role="img">
      <use href={`#${name}`} />
    </svg>
  );
}

export default Icon;
