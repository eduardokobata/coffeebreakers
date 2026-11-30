/** Logo do Marco com a variante certa para cada tema (a outra fica oculta via CSS). */
export function Logo({ variant = "horizontal", className = "" }: { variant?: "horizontal" | "stacked"; className?: string }) {
  const [file, w, h] = variant === "horizontal" ? ["logo1", 960, 270] : ["logo2", 640, 548];
  return (
    <>
      <img src={`/images/${file}.png`} alt="Marco" width={w} height={h} className={`logo-light w-auto ${className}`} />
      <img src={`/images/${file}-escuro.png`} alt="Marco" width={w} height={h} className={`logo-dark w-auto ${className}`} />
    </>
  );
}
