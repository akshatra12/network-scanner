import { motion } from 'framer-motion';
import { cn } from '../../utils/cn';

export function GlassCard({ children, className, hover = false, glow = false, onClick, ...props }) {
  const Component = hover ? motion.div : 'div';
  const motionProps = hover ? {
    whileHover: { y: -2, transition: { duration: 0.2 } },
    whileTap: { scale: 0.99 },
  } : {};

  return (
    <Component
      className={cn(
        'glass rounded-2xl',
        glow && 'border-neon-cyan',
        onClick && 'cursor-pointer',
        className
      )}
      onClick={onClick}
      {...motionProps}
      {...props}
    >
      {children}
    </Component>
  );
}
