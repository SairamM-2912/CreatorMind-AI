export type OperatingMode = 'real' | 'demo';

export type NavSection =
  | 'overview'
  | 'creator-dna'
  | 'trends'
  | 'content-xray'
  | 'repurposing'
  | 'audience'
  | 'content-gaps'
  | 'hook-doctor'
  | 'multilingual'
  | 'collaborations'
  | 'digital-twin'
  | 'settings';

export interface User {
  id: number;
  email: string;
  full_name: string;
  created_at: string;
}

export interface AuthStatus {
  authenticated: boolean;
  user: User | null;
  google_oauth_configured: boolean;
  gemini_configured: boolean;
  gemini_model: string;
}

export interface ChannelSummary {
  id: number;
  youtube_channel_id: string;
  title: string;
  description: string;
  thumbnail_url?: string | null;
  custom_url?: string | null;
  subscriber_count?: number | null;
  subscriber_count_hidden?: boolean;
  total_views?: number | null;
  video_count?: number | null;
  last_synced_at?: string | null;
  is_demo?: boolean;
}

export interface VideoSummary {
  id: number;
  youtube_video_id: string;
  title: string;
  description?: string;
  published_at?: string | null;
  duration_seconds?: number | null;
  view_count?: number | null;
  like_count?: number | null;
  comment_count?: number | null;
  tags?: string[];
  thumbnail_url?: string | null;
  is_short?: boolean;
}

export interface CreatorDNAProfile {
  id: number;
  version: number;
  channel_id?: number | null;
  niche: string;
  primary_topics: string[];
  secondary_topics: string[];
  target_audience: string;
  preferred_language: string;
  content_format: string;
  typical_video_duration: string;
  communication_style: Record<string, string>;
  content_patterns: Record<string, string[]>;
  audience_identity: Record<string, unknown>;
  summary: string;
  is_approved: boolean;
  user_edited_fields: string[];
  is_demo?: boolean;
}
