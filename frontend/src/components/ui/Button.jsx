import { motion } from 'framer-motion';
import { cn } from '../../utils/cn';

export function Button({ children, variant = 'primary', size = 'md', loading = false, icon: Icon, className, ...props }) {
  const variants = {
    primary: 'btn-primary',
    ghost: 'btn-ghost',
    danger: 'btn-danger',
    success: 'bg-green-500/20 text-green-400 border border-green-500/30 hover:bg-green-500/30 px-4 py-2 rounded-xl font-semibold text-sm transition-all',
    outline: 'border border-cyber-cyan/40 text-cyber-cyan hover:bg-cyber-cyan/10 px-4 py-2 rounded-xl font-semibold text-sm transition-all',
  };

  const sizes = {
    sm: 'px-3 py-1.5 text-xs',
    md: '',
    lg: 'px-6 py-3 text-base',
    xl: 'px-8 py-4 text-lg',
  };

  return (
    <motion.button
      whileHover={{ scale: 1.01 }}
      whileTap={{ scale: 0.97 }}
      disabled={loading || props.disabled}
      className={cn(variants[variant], sizes[size], 'flex items-center gap-2 disabled:opacity-50 disabled:cursor-not-allowed', className)}
      {...props}
    >
      {loading ? (
        <svg className="animate-spin h-4 w-4" viewBox="0 0 24 24" fill="none">
          <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
          <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
        </svg>
      ) : Icon ? <Icon size={16} /> : null}
      {children}
    </motion.button>
  );
}

export function IconButton({ icon: Icon, label, className, ...props }) {
  return (
    <motion.button
      whileHover={{ scale: 1.05 }}
      whileTap={{ scale: 0.95 }}
      title={label}
      className={cn(
        'p-2 rounded-xl text-gray-400 hover:text-white hover:bg-white/10 transition-all duration-200',
        className
      )}
      {...props}
    >
      <Icon size={18} />
    </motion.button>
  );
}
