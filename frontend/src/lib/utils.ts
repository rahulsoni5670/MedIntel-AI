import { type ClassValue, clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatDate(date: Date): string {
  return new Intl.DateTimeFormat('en-US', {
    hour: '2-digit',
    minute: '2-digit',
    hour12: true,
  }).format(date);
}

export function truncateFilename(filename: string, maxLength = 28): string {
  if (filename.length <= maxLength) return filename;
  const ext = filename.lastIndexOf('.');
  const name = ext > -1 ? filename.slice(0, ext) : filename;
  const extension = ext > -1 ? filename.slice(ext) : '';
  return `${name.slice(0, maxLength - extension.length - 3)}...${extension}`;
}
