import { useState } from 'react';

export function usePagination(totalItems: number, itemsPerPage: number) {
  const [page, setPage] = useState(1);
  const totalPages = Math.max(1, Math.ceil(totalItems / itemsPerPage));
  const hasNext = page < totalPages;
  const hasPrev = page > 1;

  const nextPage = () => {
    if (hasNext) setPage((p) => p + 1);
  };

  const prevPage = () => {
    if (hasPrev) setPage((p) => p - 1);
  };

  const goToPage = (p: number) => {
    const clamped = Math.min(Math.max(1, p), totalPages);
    setPage(clamped);
  };

  return { page, setPage: goToPage, totalPages, hasNext, hasPrev, nextPage, prevPage };
}
