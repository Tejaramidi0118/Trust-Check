import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { supabase } from '@/integrations/supabase/client';
import { useAuth } from '@/contexts/AuthContext';
import { useEffect, useState } from 'react';
import { toast } from 'sonner';
import type { Database } from '@/integrations/supabase/types';

type AnalysisResult = Database['public']['Tables']['analysis_results']['Row'];
type AnalysisStatus = Database['public']['Enums']['analysis_status'];

// Get the media URL from storage
async function getMediaUrl(filePath: string): Promise<string> {
  const { data } = supabase.storage.from('media-files').getPublicUrl(filePath);
  return data.publicUrl;
}

// Extract frames from video for analysis
async function extractVideoFrames(videoUrl: string, numFrames: number = 10): Promise<string[]> {
  return new Promise((resolve, reject) => {
    const video = document.createElement('video');
    video.crossOrigin = 'anonymous';
    video.src = videoUrl;

    const frameUrls: string[] = [];

    video.onloadedmetadata = async () => {
      const duration = video.duration;
      const canvas = document.createElement('canvas');
      const ctx = canvas.getContext('2d');

      if (!ctx) {
        reject(new Error('Failed to create canvas context'));
        return;
      }

      canvas.width = video.videoWidth;
      canvas.height = video.videoHeight;

      const captureFrame = (time: number): Promise<string> => {
        return new Promise((res) => {
          video.currentTime = time;
          video.onseeked = () => {
            ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
            const dataUrl = canvas.toDataURL('image/jpeg', 0.8);
            res(dataUrl);
          };
        });
      };

      // Capture frames at regular intervals
      for (let i = 0; i < numFrames; i++) {
        const time = (duration * i) / numFrames;
        try {
          const frameUrl = await captureFrame(time);
          frameUrls.push(frameUrl);
        } catch (e) {
          console.error(`Failed to capture frame ${i}:`, e);
        }
      }

      resolve(frameUrls);
    };

    video.onerror = () => reject(new Error('Failed to load video'));
    video.load();
  });
}

interface AnalyzeParams {
  mediaId: string;
  mediaUrl: string;
  mediaType: 'image' | 'video' | 'audio';
}

interface AnalyzeWithAIParams extends AnalyzeParams {
  filePath: string;
  referenceImagePath?: string;
  context?: string;
}

// Call the AI analysis edge function
// Call the AI analysis edge function or Local Python Backend
async function analyzeWithAI({ mediaId, mediaUrl, mediaType, filePath, referenceImagePath, context }: AnalyzeWithAIParams): Promise<void> {

  // 1. Try Local Python Backend for ALL media types
  if (['image', 'video', 'audio'].includes(mediaType)) {
    try {
      console.log(`Attempting to analyze ${mediaType} with Local Python Backend...`);

      // Download the file directly from Supabase Storage using the SDK
      // This avoids 400/403 errors with public URLs if buckets are private or tokens expire
      if (!filePath) throw new Error("File path is missing");

      console.log(`Attempting to download file from Supabase Storage: ${filePath}`);
      const { data: blob, error: downloadError } = await supabase
        .storage
        .from('media-files')
        .download(filePath);

      if (downloadError) {
        console.error("Supabase Download Error:", downloadError);
        throw new Error(`Failed to download file from storage: ${downloadError.message}`);
      }

      if (!blob) throw new Error("Downloaded blob is empty");
      console.log(`Successfully downloaded file: ${filePath}, type: ${blob.type}, size: ${blob.size} bytes`);

      // Filename extension map
      const ext = mediaType === 'video' ? 'mp4' : mediaType === 'audio' ? 'wav' : 'jpg';
      const file = new File([blob], `media.${ext}`, { type: blob.type });

      const formData = new FormData();
      formData.append('file', file);
      if (context) {
        formData.append('context', context);
      }

      const response = await fetch('http://localhost:8000/analyze/visual', {
        method: 'POST',
        body: formData,
      });

      if (!response.ok) {
        const errText = await response.text();
        console.error("Local Backend Error Details:", errText);
        throw new Error(`Local backend analysis failed: ${response.status} ${response.statusText}`);
      }

      const result = await response.json();
      console.log('Local Backend Result:', result);

      const mediaRes = result.media_analysis || result; // Handle both nested and direct
      const verdict = result.verdict || mediaRes.verdict || "Error"; // Fallback to avoid undefined
      const isFake = verdict.toString().toUpperCase().includes('FAKE') || verdict.toString().toUpperCase().includes('DECEPTIVE');
      const rawConfidence = result.confidence || 0;

      // Calculate Credibility (0-100)
      // If Fake with 90% confidence -> Credibility = 10%
      // If Real with 90% confidence -> Credibility = 90%
      let credibilityScore = isFake ? (100 - rawConfidence) : rawConfidence;
      credibilityScore = Math.round(Math.max(0, Math.min(100, credibilityScore))); // Clamp and Round

      // Logic: Determine Level
      let level: 'authentic' | 'suspicious' | 'manipulated' | 'uncertain' = 'uncertain';

      if (verdict.toUpperCase() === 'UNCERTAIN' || verdict.toUpperCase() === 'ERROR') {
        level = 'uncertain';
      } else if (isFake) {
        level = 'manipulated';
      } else {
        // If it isn't fake, and isn't uncertain, it's likely authentic (or suspicious if low confidence)
        if (credibilityScore >= 70) level = 'authentic';
        else if (credibilityScore >= 40) level = 'suspicious';
        else level = 'manipulated'; // Should not happen if isFake is false, but safe fallback
      }

      // Visual Confidence (0.0 - 1.0)
      const visualConf = rawConfidence / 100;

      // Update Supabase
      const { error } = await supabase
        .from("analysis_results")
        .update({
          credibility_score: credibilityScore,
          credibility_level: level as any, // Cast to any if enum is strict
          visual_manipulation_detected: (mediaType === 'image' || mediaType === 'video') && isFake,
          audio_manipulation_detected: (mediaType === 'audio') && isFake,
          visual_confidence: (mediaType === 'image' || mediaType === 'video') ? visualConf : undefined,
          audio_confidence: (mediaType === 'audio') ? visualConf : undefined,
          plain_explanation: result.reasoning || `Analysis Verdict: ${verdict}`,
          technical_explanation: `Type: ${mediaType}. Verdict: ${verdict}. Fake Prob: ${(mediaRes.fake_prob || 0).toFixed(2)}. Details: ${JSON.stringify(mediaRes)}`,
          status: "completed",
          completed_at: new Date().toISOString(),
        })
        .eq("media_id", mediaId);

      if (error) throw error;
      return;

    } catch (e) {
      console.warn('Local backend failed, falling back to Supabase Edge Function:', e);
    }
  }

  // 2. Fallback to Supabase Edge Function (Existing Logic) for older flows
  let frameUrls: string[] | undefined;

  // For videos, extract frames client-side (these are already base64)
  if (mediaType === 'video') {
    try {
      frameUrls = await extractVideoFrames(mediaUrl, 10);
    } catch (e) {
      console.error('Frame extraction failed:', e);
    }
  }

  const response = await fetch(
    `${import.meta.env.VITE_SUPABASE_URL}/functions/v1/analyze-media`,
    {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${import.meta.env.VITE_SUPABASE_PUBLISHABLE_KEY}`,
      },
      body: JSON.stringify({
        mediaId,
        imageUrl: mediaUrl,
        filePath,
        mediaType,
        frameUrls,
        referenceImagePath,
      }),
    }
  );

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.error || 'Analysis failed');
  }

  return response.json();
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

          if (payload.eventType === 'UPDATE' && (payload.new as any).status === 'completed') {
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

      // Create initial analysis record
      const { data: analysisRecord, error: createError } = await supabase
        .from('analysis_results')
        .insert({
          media_id: mediaId,
          status: 'processing' as AnalysisStatus,
          processing_started_at: new Date().toISOString(),
        })
        .select()
        .single();

      if (createError) throw createError;

      // Start progress simulation
      let currentProgress = 0;

      const progressInterval = setInterval(() => {
        currentProgress += Math.random() * 8;
        if (currentProgress > 90) currentProgress = 90; // Cap at 90 until AI completes
        setProgress(prev => ({ ...prev, [mediaId]: currentProgress }));
      }, 500);

      try {
        // Get the public URL for the media (used for video frame extraction)
        const mediaUrl = await getMediaUrl(mediaFile.file_path);

        // Call AI analysis with file path for direct storage access
        await analyzeWithAI({
          mediaId,
          mediaUrl,
          mediaType: mediaFile.media_type as 'image' | 'video' | 'audio',
          filePath: mediaFile.file_path,
          referenceImagePath, // Pass reference image if provided
          context, // Pass context request
        });

        clearInterval(progressInterval);
        setProgress(prev => ({ ...prev, [mediaId]: 100 }));

        // Fetch the updated analysis
        const { data, error } = await supabase
          .from('analysis_results')
          .select('*')
          .eq('media_id', mediaId)
          .single();

        if (error) throw error;
        return data;
      } catch (error) {
        clearInterval(progressInterval);

        // Update status to failed
        await supabase
          .from('analysis_results')
          .update({ status: 'failed' as AnalysisStatus })
          .eq('id', analysisRecord.id);

        throw error;
      }
    },
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['analysis'] });
      queryClient.invalidateQueries({ queryKey: ['media-files'] });
      queryClient.invalidateQueries({ queryKey: ['activity-logs'] });
    },
    onError: (error) => {
      toast.error('Analysis failed: ' + (error as Error).message);
    },
  });

  return {
    startAnalysis,
    progress,
    isAnalyzing: startAnalysis.isPending,
  };
}

export function useAnchoring() {
  const queryClient = useQueryClient();

  const anchorAnalysis = useMutation({
    mutationFn: async ({ analysisId, hash }: { analysisId: string; hash: string }) => {
      // 1. Dynamic Import to avoid SSR issues with some libs
      const { BlockchainService } = await import('@/lib/blockchain');

      // 2. Perform Blockchain Transaction
      const txHash = await BlockchainService.anchorEvidence(hash);

      console.log("Anchored TX Hash:", txHash);

      // 3. Update Database with TX ID
      const { error } = await supabase
        .from('analysis_results')
        .update({
          blockchain_tx_id: txHash,
          blockchain_verified_at: new Date().toISOString()
        })
        .eq('id', analysisId);

      if (error) throw error;

      return txHash;
    },
    onSuccess: () => {
      toast.success("Evidence successfully anchored to Polygon Blockchain!");
      queryClient.invalidateQueries({ queryKey: ['analysis'] });
    },
    onError: (err: any) => {
      console.error(err);
      toast.error(err.message || "Failed to anchor evidence.");
    }
  });

  return {
    anchorAnalysis
  };
}
