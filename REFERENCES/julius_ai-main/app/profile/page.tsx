"use client";
import React from 'react';
import { motion } from 'framer-motion';
import { User } from 'lucide-react';
import ModernHeader from '../components/ModernHeader';
import AnimatedBackground from '../components/AnimatedBackground';
import Link from 'next/link';

export default function ProfilePage() {
  return (
    <div className="min-h-screen bg-gradient-to-br from-white via-purple-50/30 to-blue-50/30 text-gray-900 overflow-hidden relative">
      <AnimatedBackground />
      <ModernHeader title="Your Profile" />

      <div className="relative z-10 p-6">
        <div className="max-w-5xl mx-auto space-y-6">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="text-center mb-8"
          >
            <div className="inline-flex items-center space-x-2 px-4 py-2 bg-purple-100/80 backdrop-blur-sm rounded-full mb-4 border border-purple-200/50">
              <User className="w-4 h-4 text-purple-600" />
              <span className="text-sm font-semibold text-purple-700">Profile</span>
            </div>
            <h1 className="text-5xl font-bold mb-3">
              <span className="bg-gradient-to-r from-purple-600 to-blue-600 bg-clip-text text-transparent">
                Your Profile
              </span>
            </h1>
            <p className="text-lg text-gray-600 mb-8">
              Authentication is currently disabled.
            </p>
            <Link href="/interview">
              <button className="px-8 py-4 bg-gradient-to-r from-purple-600 to-blue-600 text-white rounded-xl font-semibold text-lg hover:shadow-2xl hover:shadow-purple-500/50 transition-all transform hover:scale-105">
                Start Interview
              </button>
            </Link>
          </motion.div>
        </div>
      </div>
    </div>
  );
}
