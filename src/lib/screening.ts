export interface ScreeningSignal {mode:'experimental'; model_score:number; model:string; media_type:string}
export function getScreening(value: unknown): ScreeningSignal | null {
  if (!value || typeof value !== 'object' || !('screening' in value)) return null;
  const s=value.screening;
  if (!s || typeof s !== 'object' || !('mode' in s) || s.mode!=='experimental' || !('model_score' in s) || typeof s.model_score!=='number' || !Number.isFinite(s.model_score) || s.model_score<0 || s.model_score>1) return null;
  return {mode:'experimental',model_score:s.model_score,model:'model' in s && typeof s.model==='string'?s.model:'Not recorded',media_type:'media_type' in s && typeof s.media_type==='string'?s.media_type:'unknown'};
}
