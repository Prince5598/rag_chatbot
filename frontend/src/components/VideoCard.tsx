"use client";

import { motion } from "framer-motion";
import { Play, Clock, Calendar, User, Hash, Eye, Heart, MessageCircle } from "lucide-react";
import { VideoMetadata } from "@/types";
import { EngagementBadge } from "./EngagementBadge";

interface VideoCardProps {
  video: VideoMetadata;
  index: number;
  onPlayHook: () => void;
}

export function VideoCard({ video, index, onPlayHook }: VideoCardProps) {
  const isA = video.video_id === "A";
  const accentColor = isA ? "cyan" : "purple";

  return (
    <motion.div
      initial={{ opacity: 0, x: isA ? -30 : 30 }}
      animate={{ opacity: 1, x: 0 }}
      transition={{ duration: 0.5, delay: index * 0.15 }}
      className={`relative group rounded-2xl bg-slate-900/50 backdrop-blur-xl border ${isA ? "border-cyan-500/20" : "border-purple-500/20"} overflow-hidden`}
    >
      <div className="relative p-5">
        <div className="flex items-start justify-between mb-4">
          <div className="flex items-center gap-3">
            <div className={`w-10 h-10 rounded-xl bg-${accentColor}-500/20 flex items-center justify-center border border-${accentColor}-500/30`}>
              <span className={`text-${accentColor}-400 font-bold`}>{video.video_id}</span>
            </div>
            <div>
              <div className="text-xs text-slate-500 uppercase tracking-wider font-medium">
                {video.platform}
              </div>
              <div className="text-white font-semibold line-clamp-1">{video.title}</div>
            </div>
          </div>
          <EngagementBadge rate={video.engagement_rate} />
        </div>

        {video.thumbnail_url && (
          <motion.div
            whileHover={{ scale: 1.03 }}
            className="relative aspect-video rounded-xl overflow-hidden mb-4 bg-slate-800"
          >
            <img
              src={video.thumbnail_url}
              alt={video.title}
              className="w-full h-full object-cover"
            />
            <div className="absolute inset-0 bg-gradient-to-t from-slate-900/60 to-transparent" />
            <motion.button
              whileHover={{ scale: 1.1 }}
              whileTap={{ scale: 0.9 }}
              onClick={onPlayHook}
              className="absolute bottom-3 left-3 flex items-center gap-2 px-3 py-1.5 rounded-lg bg-white/10 backdrop-blur-md border border-white/20 text-white text-xs font-medium hover:bg-white/20 transition"
            >
              <Play size={12} fill="currentColor" />
              Play Hook (0:00-0:05)
            </motion.button>
          </motion.div>
        )}

        <div className="grid grid-cols-2 gap-3 mb-4">
          <StatItem icon={<Eye size={14} />} label="Views" value={video.views.toLocaleString()} />
          <StatItem icon={<Heart size={14} />} label="Likes" value={video.likes.toLocaleString()} />
          <StatItem icon={<MessageCircle size={14} />} label="Comments" value={video.comments.toLocaleString()} />
          <StatItem icon={<Clock size={14} />} label="Duration" value={`${video.duration}s`} />
        </div>

        <div className="flex items-center gap-2 text-sm text-slate-400 mb-3">
          <User size={14} />
          <span>{video.creator}</span>
          {video.follower_count && (
            <span className="text-slate-600">• {video.follower_count.toLocaleString()} followers</span>
          )}
        </div>

        {video.upload_date && (
          <div className="flex items-center gap-2 text-xs text-slate-500 mb-3">
            <Calendar size={12} />
            <span>{video.upload_date}</span>
          </div>
        )}

        {video.hashtags.length > 0 && (
          <div className="flex flex-wrap gap-1.5">
            <Hash size={12} className="text-slate-600 mt-0.5" />
            {video.hashtags.slice(0, 5).map((tag, i) => (
              <motion.span
                key={i}
                initial={{ opacity: 0, scale: 0.8 }}
                animate={{ opacity: 1, scale: 1 }}
                transition={{ delay: i * 0.05 }}
                className="px-2 py-0.5 rounded-md bg-slate-800 text-slate-400 text-xs border border-slate-700/50"
              >
                #{tag}
              </motion.span>
            ))}
          </div>
        )}
      </div>
    </motion.div>
  );
}

function StatItem({ icon, label, value }: { icon: React.ReactNode; label: string; value: string }) {
  return (
    <div className="flex items-center gap-2 p-2.5 rounded-lg bg-slate-800/50 border border-slate-700/30">
      <div className="text-slate-500">{icon}</div>
      <div>
        <div className="text-white font-semibold text-sm">{value}</div>
        <div className="text-slate-500 text-xs">{label}</div>
      </div>
    </div>
  );
}