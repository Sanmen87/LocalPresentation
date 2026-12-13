export interface AssetSettings { engine:'legacy'|'v1'|'v2';quality_mode?:'fast'|'quality'|'hybrid';quality_provider?:string;research_acknowledged?:boolean;usage_mode?:'research'|'commercial';mode:'manual'|'automatic'|'assisted';checkpoint:string;variants:number;steps:number;profile:'conservative'|'balanced'|'quality' }
export interface AssetResource { provider_id?:string;routing_reason?:string;provider_parameters?:Record<string,unknown>;resource_id:string;slide_position:number;slide_id:string;element_id:string|null;category:string;media_role:string;provider:string;required:boolean;purpose:string;reason:string;status:string;job_id:string|null;selected_variant:number|null;width:number;height:number;positive_prompt:string }
export interface AssetPlan { version:'1.0'|'2.0';source_hash:string;imagery_style:Record<string,unknown>;resources:AssetResource[] }
export interface CanvasSpec {
  version: '1.0'; width: number; height: number; unit: 'px' | 'mm' | 'pt'; preset?: 'custom' | 'legacy' | '16:9' | '4:3' | 'a4' | 'a5' | 'square' | '9:16';
  orientation?: 'portrait' | 'landscape' | 'square' | null; physical_size?: { width_mm: number; height_mm: number } | null;
  safe_margins?: { top: number; right: number; bottom: number; left: number } | null; raster_dpi?: number; limits?: 'bounded-v1';
}
export interface Brief {
  canvas?: CanvasSpec | null;
  experimental_design?:'legacy'|'kimi-editorial-v1'|'kimi-rich-v1';
  asset_settings?:AssetSettings;
  deck_director?:'legacy'|'v1';director_locks?:Record<number,{family:CompositionSpec['layout_family']}>;
  name: string; topic: string; audience: string; slide_count: number; language: 'ru' | 'en'; style: 'editorial' | 'midnight' | 'botanical' | 'custom' | 'template'; template_id?: string | null; design_prompt?: string; include_images?: boolean;
  source_text?: string; context_tokens?: number | null;
  semantic_design?: boolean; vision_review?: boolean; image_policy?: 'auto' | 'required' | 'off'; slide_image_policies?: Record<number, 'auto' | 'required' | 'off'>;
  composition_engine?: 'legacy' | 'v2';
  art_direction_engine?: 'legacy' | 'v1'; art_direction_style?: 'editorial'|'corporate'|'technical'|'educational'|'minimal'|'marketing'; typography_engine?: 'legacy' | 'v2'; typography_profile?: TypographyProfile;
  slide_count_mode?: 'exact' | 'target' | 'auto'; tolerance?: number; min_slides?: number; max_slides?: number;
  template_tint?: string | null;
  template_variant?: string | null; heading_font?: FontFamily | null; body_font?: FontFamily | null; typography_scale?: number; layout_choices?: Record<number, LayoutName>;
}
export type LayoutName = 'cover' | 'content' | 'closing' | 'split_media' | 'cards' | 'columns' | 'statement' | 'section'
export type DesignSelection = Pick<Brief, 'experimental_design' | 'asset_settings' | 'style' | 'template_id' | 'template_tint' | 'template_variant' | 'heading_font' | 'body_font' | 'typography_scale' | 'layout_choices' | 'design_prompt' | 'include_images' | 'image_policy' | 'slide_image_policies' | 'semantic_design' | 'vision_review' | 'composition_engine' | 'typography_engine' | 'typography_profile' | 'art_direction_engine' | 'art_direction_style' | 'deck_director' | 'director_locks'>
export type TypographyProfile = 'corporate' | 'editorial' | 'educational' | 'technological' | 'minimal' | 'marketing'
export type TypographyRole = 'display' | 'hero_statement' | 'cover_title' | 'slide_title' | 'section_title' | 'card_title' | 'lead' | 'body_large' | 'body' | 'supporting_text' | 'caption' | 'eyebrow' | 'quote' | 'metric' | 'call_to_action' | 'footer'
export interface TextStyle { version: '2.0'; role: TypographyRole; dominant: boolean; spans: {start:number;end:number;text:string;weight?:400|600|700|null;color?:string|null}[] }
export interface OutlineSlide { title: string; purpose: string; bullets: string[]; notes: string; image_prompt: string }
export interface Outline { slides: OutlineSlide[] }
export interface SlideVisualIntent {
  slide_position:number;narrative_role:string;attention_target:string;preferred_compositions:string[];preferred_grammar:string;
  density:string;visual_continuity:string;design_reason:string;icons:string[];
  resource:{kind:string;priority:string;placement:string;aspect_ratio:string;purpose:string;data_quotes:string[]};
}
export interface DeckVisualPlan {
  version:'1.0';storytelling_strategy:string;rhythm:string;diversity_rule:string;consistency_requirements:string;media_strategy:string;
  sections:{start:number;end:number;role:string;reason:string}[];slides:SlideVisualIntent[];
}
export interface DeckQualityReport {
  version:'1.0';facts:{slide_count:number;semantic_icon_slides:number};
  slides:{slide_position:number;family:string;grammar:string;icons:string[];actual_resource?:string;deviations:{reason:string}[]}[];
  potential_monotonous_sections:{positions:number[];assessment:string}[];
  placement_reviews:{slide_position:number}[];
}
export interface Storyboard { version: '1.0'; status: 'draft' | 'approved' | 'designed'; outline: Outline; source_run_id?: string | null; provider: string; model: string; rewritten: Record<number, string> }
export interface ThemeColors { background: string; surface: string; foreground: string; heading: string; accent: string; muted: string; on_accent: string }
export interface GradientStop { color: string; opacity: number; offset: number }
export interface GradientLayer { kind: 'radial' | 'linear'; shape?: 'circle' | 'ellipse'; center_x: number; center_y: number; angle: number; spread: number; stops: GradientStop[] }
export interface BackgroundPattern { kind: 'grid' | 'dots'; color: string; opacity: number; spacing: number; thickness: number }
export interface BackgroundStyle { layers: GradientLayer[]; pattern?: BackgroundPattern | null }
export type TemplateCategory = 'education' | 'business' | 'technology' | 'creative' | 'focus' | 'personal'
export type FontFamily = 'Arial' | 'Georgia' | 'Verdana' | 'Tahoma' | 'Trebuchet MS' | 'Courier New'
export interface FontAsset { id: string; project_id: string; name: string; family: string; byte_size: number; created_at: string; face?:string;weight_min?:number;weight_max?:number;requested_family?:FontFamily;substitution?:boolean;cyrillic?:boolean;requested_weight?:number;actual_weight?:number;weight_adjusted?:boolean }
export interface Element {
  vector?: { version: 'vector.v1'; mode: 'line' | 'solid'; opacity: number; contours: [number,number][][] }
  protection?: ObjectProtection | null;
  icon_id?: string | null; icon_badge?:boolean
  id: string; kind: 'text' | 'shape' | 'image' | 'connector' | 'icon'; role: 'eyebrow' | 'title' | 'body' | 'decoration' | 'footer';
  group_id?: string | null; shape_purpose?: 'decoration' | 'background_panel' | 'semantic_container' | 'diagram_node' | null;
  text_style?: TextStyle | null; container_style?: 'panel' | 'plain' | null;
  x: number; y: number; width: number; height: number; z_index: number; text: string;
  font_family?: FontFamily | null; font_asset_id?: string | null; text_align?: 'left' | 'center' | 'right'; line_height?: number | null;
  font_size: number; color: string; fill: string; weight: 400 | 600 | 700; radius: number;
  asset_id?: string | null; alt?: string; object_fit?: 'cover' | 'contain'; focal_x?: number; focal_y?: number;
  image_prompt?: string;
  image_generation?: ImageGeneration | null;
  image_media?: ImageMedia | null;
  effects?: BlockEffects | null;
  connector_from?: string | null; connector_to?: string | null; connector_anchor?: 'auto' | 'left' | 'center'; stroke_width?: number;
  ai?: AITrace | null;
}
export interface ObjectProtection {
  version: '1.0'; provenance: 'user' | 'imported' | 'generated' | 'unknown';
  layout: boolean; style: boolean; content: boolean;
}
export interface AITrace { provider: 'mock' | 'lmstudio' | 'ollama' | 'comfyui'; model: string; instruction: string; created_at: string }
export type PhotoFramePreset = 'none' | 'soft' | 'floating' | 'line' | 'photo' | 'polaroid' | 'matte' | 'offset' | 'gradient' | 'inset' | 'circle' | 'browser' | 'corners' | 'cut' | 'tape' | 'leaf' | 'stack'
export interface BlockEffects { shadow: 'none' | 'soft' | 'floating'; frame: Exclude<PhotoFramePreset, 'soft' | 'floating'>; frame_color: string; border_color: string; border_width: number; frame_width: number; secondary_color?: string; gradient_angle?: number; offset?: number; rotation?: number; caption?: string; caption_color?: string }
export interface ImageVariant { index: number; asset: ImageAsset; patch: Partial<Element> }
export interface SDXLImageGeneration { effective_prompt?: string | null; palette_profile_sha256?: string | null; provider: 'mock' | 'comfyui'; job_id: string; workflow: 'txt2img.v1' | 'img2img.v1'; checkpoint: string; family: 'sd15' | 'sdxl'; prompt: string; negative_prompt: string; seed: number; width: number; height: number; steps: number; cfg: number; sampler?: 'euler' | 'dpmpp_2m'; scheduler?: 'normal' | 'karras'; denoise?: number; profile?: 'conservative' | 'balanced' | 'quality'; source_asset_id?: string | null; source_sha256?: string | null; variant_index?: number; variant_count?: number }
export interface ImageTask { completed_variants?: number; requested_variants?: number; remote_unconfirmed?: boolean; id: string; project_id: string; project_revision: number; status: 'queued' | 'running' | 'completed' | 'failed' | 'interrupted' | 'cancelled'; stage: string; progress: number; provider: string; error: string | null; sequence: number; attempts: number; created_at: string; updated_at: string; result: { asset: ImageAsset; slide_id: string; element_id: string; baseline_element: Element; patch: Partial<Element>; mock: boolean; variants?: ImageVariant[] } | null }
export interface ImageStatus { provider: string; mock: boolean; connected: boolean; checkpoints: string[]; workflows: string[]; error: string | null; gpu: { devices: { name: string; vram_total: number; vram_free: number; type: string }[]; observed_at: number } | null }
export interface DesignTemplate { id: string; name: string; description: string; revision: number; created_at: string; theme: Theme; font_count: number; supports_images: boolean; source_provider: string; preview_background?: string; preview_style?: BackgroundStyle | null; category?: TemplateCategory; builtin_key?: string | null; tint_color?: string | null;
  professional?: {key:string; concept:string; recipes:{role:string; layouts:string[]; motifs:string[]; treatments:string[]; placement:string}[]; art:{medium:string; lighting:string; texture:string; angle:string} };
  catalog_collection?: 'curated' | 'recent' | 'classic' | 'personal'; catalog_order?: number;
  version?: string; variants?: { id: string; name: string; colors: ThemeColors }[]; layouts?: LayoutName[]; tokens?: { colors: ThemeColors; typography: { heading_font: FontFamily; body_font: FontFamily } } | null }
export interface Slide {
  id: string; title: string; layout: 'hero' | 'cards' | 'split' | 'closing' | 'custom'; elements: Element[]; notes: string; source_ids: string[]; source_chunk_ids?: string[]; background?: string | null; background_style?: BackgroundStyle | null; ai?: AITrace | null;
  semantic_kind?: 'text' | 'cards' | 'comparison' | 'process' | 'callout' | null; composition?: CompositionSpec | null;
}
export interface CompositionSpec {
  version: '2.0' | '2.1' | '2.2'; layout_family: 'text-only' | 'media-left' | 'media-right' | 'media-bottom' | 'full-bleed-left' | 'full-bleed-right' | 'asymmetric-split' | 'hero-statement' | 'comparison' | 'bento' | 'process' | 'editorial' | 'cover' | 'closing';
  visual_emphasis: 'title' | 'content' | 'media' | 'balanced' | 'key_statement' | 'question' | 'metric' | 'quote' | 'warning' | 'diagram' | 'call_to_action'; emphasis_quote?:string; media_placement: 'none' | 'left' | 'right' | 'bottom' | 'background'; media_aspect_ratio: 'auto' | '16:9' | '4:3' | '1:1' | '3:4'; content_density: 'airy' | 'regular' | 'compact'; alignment: 'left' | 'center' | 'right'; spacing: 'tight' | 'normal' | 'relaxed'; grouping: 'preserve' | 'rows' | 'grid'; typography_variant: 'display' | 'editorial' | 'compact';
}
export interface Theme { name: string; background: string; background_style?: BackgroundStyle | null; foreground: string; accent: string; surface: string; font: FontFamily; font_asset_id?: string | null }
export interface Presentation {
  schema_version: '1.7' | '1.8' | '1.9' | '1.10' | '1.11' | '1.12' | '1.13' | '1.14' | '1.15' | '1.16' | '1.17' | '1.18' | '1.19' | '1.20'; project_id: string; title: string; language: 'ru' | 'en'; width: number; height: number; canvas?: CanvasSpec | null;
  theme: Theme; slides: Slide[]; generation: Record<string, string>
}
export interface ImageAsset {
  alpha?:AlphaAnalysis|null;sha256?:string;
  id: string; project_id: string; name: string; media_type: string; width: number; height: number; byte_size: number; created_at: string;
  source?: { task_id: string; slide_id: string; element_id: string; prompt: string; image_generation: ImageGeneration | null; image_media?:ImageMedia|null; ai: Element['ai']; mock: boolean } | null;
}
export interface Project {
  id: string; brief: Brief; presentation: Presentation | null; revision: number; created_at: string; updated_at: string;
  deleted_at?: string | null; has_presentation?: boolean; slide_count?: number; preview_slide_id?: string | null;
  template_name?: string | null;
  style_profile?: StyleProfile | null;
  storyboard?: Storyboard | null;
}

export interface ReferenceSettings {
  tags: string[]; comment: string; kind: 'presentation' | 'palette' | 'typography' | 'layout' | 'image' | 'brand' | 'negative';
  priority: number; scope: 'project' | 'slides' | 'element'; slides: number[]; element_id: string | null;
  element_slide?: number | null;
  use_palette: boolean; use_typography: boolean; use_layout: boolean; use_imagery: boolean;
}
export interface StyleObservation {
  palette: Pick<Theme, 'background' | 'background_style' | 'foreground' | 'accent' | 'surface' | 'font'>;
  typography: string; composition: string; image_style: string; density: 'airy' | 'balanced' | 'dense'; caveats: string;
}
export interface StyleEvidence { reference_id: string; project_id: string; name: string; sha256: string; provider: string; model: string; page: number; settings: ReferenceSettings }
export interface StyleProfile {
 art_direction?:Record<string,string|null>|null;
  version: '1.0'; enabled: boolean; palette: StyleObservation['palette']; typography: string; composition: string; image_style: string;
  density: StyleObservation['density']; avoid: string[]; apply_palette: boolean; apply_typography: boolean;
  evidence: StyleEvidence[]; overrides: { evidence: StyleEvidence; observation: StyleObservation }[];
}
export interface ProjectFile {
  metadata?: Record<string, unknown>;
  id: string; project_id: string; name: string; role: 'source' | 'reference'; media_type: string; byte_size: number; sha256: string;
  settings: ReferenceSettings; created_at: string; pages: number; text_characters: number; warnings: string[];
  previews: { page: number; palette: string[] }[];
  analysis: null | { provider: string; model: string; page: number; created_at: string; observation: StyleObservation };
  text?: string; project_revision?: number;
}
export interface Run {
  workflow?: 'legacy' | 'text' | 'design';
  id: string; project_id: string; status: 'queued' | 'running' | 'completed' | 'failed' | 'cancelled' | 'interrupted' | 'awaiting_selection';
  stage: 'asset_plan' | 'assets' | 'media_compose' | 'plan' | 'outline' | 'design' | 'deck_visual' | 'visual' | 'composition' | 'qa' | 'compose' | 'render'; progress: number; sequence: number; provider: string; model: string; completed_slides?: number;
  has_deck_director?:boolean;has_visual_assets?:boolean;
  has_visual?: boolean;
  has_composition?: boolean;
  has_planning?: boolean; plan_ready?: boolean; planned_slide_count?: number | null; analyzed_chunks?: number;
  error: string | null; attempts: Record<string, number>; created_at: string; updated_at: string
}
export interface System {
  provider: string; model: string; mock: boolean; pdf_available: boolean; cpu_percent: number;
  generation_config?: { context_default: number; output_tokens: number; context_app_max: number };
  provider_status?: { connected: boolean; model_available: boolean | null; vision: boolean | null; loaded: boolean | null; display_name: string | null; error: string | null; max_context_length?: number | null; loaded_context_length?: number | null } | null;
  ram_total_bytes: number; ram_used_bytes: number; ram_percent: number; active_provider: string | null; release_warning: string | null;
  gpu?: ImageStatus['gpu']; gpu_note?: string;
}

export interface AlphaAnalysis { version:'1.0';width:number;height:number;alpha_sha256:string;minimum:number;maximum:number;transparent_pixels:number;partial_pixels:number;opaque_pixels:number;visible_bbox:[number,number,number,number]|null;solid_bbox:[number,number,number,number]|null;visible_fraction:number;has_transparency:boolean }
export type AssetPurpose = 'illustration'|'transparent_cutout'|'floating_object'|'hero_object'|'isolated_concept'|'foreground_decoration'
export interface ImageMedia {version:'1.0';kind:'rectangular'|'full_bleed'|'supporting'|'isolated_object'|'background';purpose:AssetPurpose;alpha:AlphaAnalysis|null;asset_sha256?:string|null;overlap_policy:'no_visible_text_overlap'|'explicit_background'}
export interface QwenImageGeneration {provider:'comfyui';provider_id:'qwen-image21-turbo';model_id:string;workflow:'qwen-image21-turbo.gguf.xpu.v1';job_id:string;mode:'txt2img'|'reference_edit';prompt:string;effective_prompt:string;prompt_compilation:Record<string,unknown>;seed:number;width:number;height:number;steps:8;cfg:1;sampler:'euler';sigmas:number[];vae_device:'cpu';source_asset_id?:string|null;variant_index:number;variant_count:number;usage_mode:'research'|'commercial';license_status:string;alpha?:AlphaAnalysis|null}
export interface ProviderImageGeneration {version:'image-provider.v1';provider:'comfyui'|'mock';provider_id:string;model_id:string;workflow:string;job_id:string;prompt:string;effective_prompt:string;parameters:Record<string,unknown>;prompt_compilation:Record<string,unknown>;seed:number;width:number;height:number;source_asset_id?:string|null;variant_index:number;variant_count:number;license_status:string;alpha?:AlphaAnalysis|null}
export type ImageGeneration=SDXLImageGeneration|QwenImageGeneration|ProviderImageGeneration
export interface ImageProviderDescriptor {version:'1.0';id:string;label:string;experimental:boolean;model_ids:string[];workflow_versions:string[];formats:string[];native_alpha:boolean;reference_editing:boolean;image_to_image:boolean;negative_prompt:boolean;parameters:Record<string,unknown>;resources:Record<string,unknown>;license:{url?:string;description:string};limitations:string[];enabled:boolean;commercial_authorized?:boolean;status:ImageStatus}
export interface ImageProviders {version:'1.0';default:string;providers:ImageProviderDescriptor[]}
