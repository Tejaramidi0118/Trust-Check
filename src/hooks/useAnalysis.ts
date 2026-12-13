import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { supabase } from '@/integrations/supabase/client';
import { useAuth } from '@/contexts/AuthContext';
import { useEffect, useState } from 'react';
import { toast } from 'sonner';
import type { Database } from '@/integrations/supabase/types';

type AnalysisResult = Database['public']['Tables']['analysis_results']['Row'];
type AnalysisStatus = Database['public']['Enums']['analysis_status'];

interface AnalyzeWithAIParams {
  mediaId: string;
  filePath: string;
  mediaType: 'image' | 'video' | 'audio';
}

async function analyzeWithAI({ mediaId, filePath, mediaType }: AnalyzeWithAIParams): Promise<void> {
  const {data: blob, error: downloadError} = await supabase.storage.from('media-files').download(filePath);
  if (downloadError || !blob) throw new Error('Could not read your saved file. Please try again.');
  const form = new FormData();
  form.append('file', blob, filePath.split('/').pop() || 'media');
  const response = await fetch('/analyze/visual', {method:'POST', body:form, signal:AbortSignal.timeout(120000)});
  const result = await response.json().catch(() => null);
  if (!response.ok) throw new Error(result?.detail || 'Screening is unavailable. No authenticity conclusion was made.');
  if (result?.mode !== 'experimental' || typeof result.model_score !== 'number' || !Number.isFinite(result.model_score) || result.model_score < 0 || result.model_score > 1) {
    throw new Error('The detector did not return a usable model signal.');
  }
  const {error} = await supabase.from('analysis_results').update({
    credibility_score: null,
    credibility_level: 'uncertain',
    visual_manipulation_detected: null,
    audio_manipulation_detected: null,
    visual_confidence: null,
    audio_confidence: null,
    heatmap_data: {screening: {model_score:result.model_score, model:result.model, media_type:mediaType, mode:'experimental'}},
    plain_explanation: result.reasoning,
    technical_explanation: 'Experimental screening; no authenticity verdict. No spatial heatmap or additional forensic checks were performed.',
    status:'completed', completed_at:new Date().toISOString(),
  }).eq('media_id',mediaId);
  if (error) throw error;
}

export function useAnalysis(mediaId?: string) {
  const { user } = useAuth();
  const queryClient = useQueryClient();

  const analysisQuery = useQuery({
    queryKey: ['analysis', mediaId],
    queryFn: async () => {
      if (!mediaId) return null;

      const { data, error } = await supabase
        .from('analysis_results')
        .select('*')
        .eq('media_id', mediaId)
        .single();

      if (error && error.code !== 'PGRST116') throw error;
      return data as AnalysisResult | null;
    },
    enabled: !!user && !!mediaId,
  });

  // Real-time subscription for analysis updates
  useEffect(() => {
    if (!user || !mediaId) return;

    const channel = supabase
      .channel(`analysis-${mediaId}`)
      .on(
        'postgres_changes',
        {
          event: '*',
          schema: 'public',
          table: 'analysis_results',
          filter: `media_id=eq.${mediaId}`,
        },
        (payload) => {
          queryClient.invalidateQueries({ queryKey: ['analysis', mediaId] });

          if (payload.eventType === 'UPDATE' && payload.new.status === 'completed') {
            toast.success('Analysis completed!');
          }
        }
      )
      .subscribe();

    return () => {
      supabase.removeChannel(channel);
    };
  }, [user, mediaId, queryClient]);

  return {
    analysis: analysisQuery.data,
    isLoading: analysisQuery.isLoading,
    error: analysisQuery.error,
  };
}

export function useStartAnalysis() {
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const [progress, setProgress] = useState<Record<string, number>>({});

  const startAnalysis = useMutation({
    mutationFn: async ({ mediaId, referenceImagePath, context }: { mediaId: string; referenceImagePath?: string; context?: string }) => {
      // Get the media file to get the file path and type
      const { data: mediaFile, error: mediaError } = await supabase
        .from('media_files')
        .select('file_path, media_type')
        .eq('id', mediaId)
        .single();

      if (mediaError) throw mediaError;

      const {data: existing, error: existingError} = await supabase.from('analysis_results').select('id').eq('media_id',mediaId).maybeSingle();
      if (existingError) throw existingError;
      // Reuse the record on a retry.

      const { data: analysisRecord, error: createError } = await supabase
        .from('analysis_results')
        .upsert({
          ...(existing ? {id: existing.id} : {}),
          media_id: mediaId,
          status: 'processing' as AnalysisStatus,
          processing_started_at: new Date().toISOString(),
        })
        .select()
        .single();

      if (createError) throw createError;

      setProgress(prev => ({...prev, [mediaId]: 0}));
      try {
        await analyzeWithAI({mediaId, mediaType: mediaFile.media_type as 'image' | 'video' | 'audio', filePath:mediaFile.file_path});
        setProgress(prev => ({...prev, [mediaId]:100}));

        // Fetch the updated analysis
        const { data, error } = await supabase
          .from('analysis_results')
          .select('*')
          .eq('media_id', mediaId)
          .single();

        if (error) throw error;
        return data;
      } catch (error) {


        // Update status to failed
        await supabase
          .from('analysis_results')
          .update({ status: 'failed' as AnalysisStatus, plain_explanation: error instanceof Error ? error.message : 'Screening unavailable. No conclusion was made.' })
          .eq('id', analysisRecord.id);

        throw error;
      }
    },
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['analysis'] });
      queryClient.invalidateQueries({ queryKey: ['media-files'] });
      queryClient.invalidateQueries({ queryKey: ['stats'] });
      queryClient.invalidateQueries({ queryKey: ['activity-logs'] });
    },
    onError: (error) => {
      queryClient.invalidateQueries({ queryKey: ['analysis'] });
      queryClient.invalidateQueries({ queryKey: ['stats'] });
      toast.error('Screening unavailable: ' + (error as Error).message);
    },
  });

  return {
    startAnalysis,
    progress,
    isAnalyzing: startAnalysis.isPending,
  };
}
