import styles from "./brand-logo.module.css";

export function BrandLogo({ className, label }: { className: string; label?: string }) {
  return (
    <span
      className={`${styles.mark} ${className}`}
      role={label ? "img" : undefined}
      aria-label={label}
      aria-hidden={label ? undefined : true}
    />
  );
}
