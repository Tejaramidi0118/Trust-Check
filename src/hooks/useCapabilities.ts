import { hosted } from '@/lib/runtime';
import { useQuery } from '@tanstack/react-query';
export function useCapabilities() {
  return useQuery({queryKey:['capabilities'], queryFn:async () => {
    if (hosted) return {frontier:false, media_screening:'unavailable' as const,
      message:'Use the image or video checker above for a prediction. Saving a file does not run a check.'};
    const response = await fetch('/capabilities', {signal: AbortSignal.timeout(10000)});
    if (!response.ok) throw new Error('Screening service is unreachable. Saving files to your case is still available.');
    return await response.json() as {frontier: boolean; media_screening: 'experimental' | 'unavailable'; message: string};
  }, staleTime:30000, retry:false});
}
