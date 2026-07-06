from flask import Flask, render_template_string, request, jsonify, session, redirect, url_for
import requests
import json
import time
import os
import hashlib
import secrets
from datetime import datetime
import base64
import re

app = Flask(__name__)
app.secret_key = secrets.token_hex(32)

# ===== قاعدة بيانات المستخدمين (في الذاكرة) =====
USERS_DB = {}
SESSIONS = {}

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

# ===== قالب HTML المتكامل مع الواجهة الترحيبية =====
HTML_TEMPLATE = '''
<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>🧠 Vex-Worm GPT - منصة الذكاء الاصطناعي</title>
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css" />
    <link href="https://fonts.googleapis.com/css2?family=Cairo:wght@300;400;600;700;800;900&display=swap" rel="stylesheet">
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
            font-family: 'Cairo', 'Segoe UI', sans-serif;
        }

        :root {
            --primary: #00c851;
            --primary-dark: #009944;
            --primary-light: #00e676;
            --secondary: #00e676;
            --bg-dark: #0a0a0f;
            --bg-card: rgba(255, 255, 255, 0.05);
            --text-primary: #ffffff;
            --text-secondary: #b0b0c8;
            --border-color: rgba(255, 255, 255, 0.08);
            --shadow-glow: 0 0 60px rgba(0, 200, 81, 0.2);
            --radius: 20px;
        }

        body {
            background: var(--bg-dark);
            color: var(--text-primary);
            min-height: 100vh;
            overflow-x: hidden;
        }

        /* ===== الواجهة الترحيبية ===== */
        .hero-section {
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 40px 20px;
            background: linear-gradient(135deg, #0a0a0f 0%, #0d1a0d 50%, #0a0a0f 100%);
            position: relative;
            overflow: hidden;
        }

        .hero-section::before {
            content: '';
            position: absolute;
            top: -50%;
            left: -50%;
            width: 200%;
            height: 200%;
            background: radial-gradient(ellipse at center, rgba(0, 200, 81, 0.05) 0%, transparent 70%);
            animation: pulseGlow 8s ease-in-out infinite;
        }

        @keyframes pulseGlow {
            0%, 100% { transform: scale(1); opacity: 0.5; }
            50% { transform: scale(1.2); opacity: 1; }
        }

        .hero-content {
            max-width: 1000px;
            width: 100%;
            text-align: center;
            position: relative;
            z-index: 1;
        }

        /* ===== شعار الواجهة ===== */
        .hero-logo {
            margin-bottom: 30px;
        }

        .hero-logo .icon {
            font-size: 5rem;
            background: linear-gradient(135deg, var(--primary), var(--primary-light));
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            display: inline-block;
            animation: floatIcon 3s ease-in-out infinite;
        }

        @keyframes floatIcon {
            0%, 100% { transform: translateY(0); }
            50% { transform: translateY(-10px); }
        }

        .hero-logo h1 {
            font-size: 4rem;
            font-weight: 900;
            background: linear-gradient(135deg, #ffffff 0%, var(--primary-light) 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-top: 10px;
            letter-spacing: 2px;
        }

        .hero-logo .subtitle {
            font-size: 1.3rem;
            color: var(--text-secondary);
            margin-top: 10px;
            font-weight: 300;
            letter-spacing: 1px;
        }

        .hero-logo .subtitle span {
            color: var(--primary);
            font-weight: 700;
        }

        /* ===== بطاقات المميزات ===== */
        .features-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin: 40px 0;
        }

        .feature-card {
            background: rgba(255, 255, 255, 0.03);
            border: 1px solid rgba(0, 200, 81, 0.15);
            border-radius: 16px;
            padding: 25px 20px;
            transition: all 0.4s ease;
            backdrop-filter: blur(10px);
        }

        .feature-card:hover {
            transform: translateY(-8px);
            border-color: var(--primary);
            box-shadow: 0 20px 40px rgba(0, 200, 81, 0.1);
            background: rgba(0, 200, 81, 0.05);
        }

        .feature-card .icon {
            font-size: 2.2rem;
            color: var(--primary);
            margin-bottom: 12px;
            display: block;
        }

        .feature-card h4 {
            font-size: 1.1rem;
            font-weight: 700;
            color: var(--text-primary);
            margin-bottom: 6px;
        }

        .feature-card p {
            font-size: 0.85rem;
            color: var(--text-secondary);
            line-height: 1.5;
        }

        /* ===== زر ابدأ الآن ===== */
        .hero-btn {
            display: inline-flex;
            align-items: center;
            gap: 15px;
            padding: 18px 50px;
            background: linear-gradient(135deg, var(--primary), var(--primary-dark));
            color: white;
            font-size: 1.3rem;
            font-weight: 700;
            border: none;
            border-radius: 60px;
            cursor: pointer;
            transition: all 0.4s ease;
            box-shadow: 0 10px 40px rgba(0, 200, 81, 0.3);
            text-decoration: none;
            margin-top: 10px;
            position: relative;
            overflow: hidden;
        }

        .hero-btn::before {
            content: '';
            position: absolute;
            top: -50%;
            left: -50%;
            width: 200%;
            height: 200%;
            background: radial-gradient(circle, rgba(255,255,255,0.1) 0%, transparent 60%);
            animation: btnShine 3s ease-in-out infinite;
        }

        @keyframes btnShine {
            0%, 100% { transform: translate(-30%, -30%); }
            50% { transform: translate(30%, 30%); }
        }

        .hero-btn:hover {
            transform: translateY(-3px) scale(1.02);
            box-shadow: 0 15px 50px rgba(0, 200, 81, 0.5);
        }

        .hero-btn:active {
            transform: scale(0.97);
        }

        .hero-btn i {
            font-size: 1.4rem;
            animation: btnArrow 1.5s ease-in-out infinite;
        }

        @keyframes btnArrow {
            0%, 100% { transform: translateX(0); }
            50% { transform: translateX(8px); }
        }

        /* ===== إحصائيات ===== */
        .hero-stats {
            display: flex;
            justify-content: center;
            gap: 40px;
            margin-top: 40px;
            flex-wrap: wrap;
        }

        .stat-item {
            text-align: center;
        }

        .stat-item .number {
            font-size: 2rem;
            font-weight: 800;
            color: var(--primary);
            display: block;
        }

        .stat-item .label {
            font-size: 0.85rem;
            color: var(--text-secondary);
        }

        /* ===== شاشة تسجيل الدخول (مخفية حتى الضغط على ابدأ الآن) ===== */
        .auth-overlay {
            display: none;
            position: fixed;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: rgba(0, 0, 0, 0.85);
            z-index: 9999;
            align-items: center;
            justify-content: center;
            padding: 20px;
            backdrop-filter: blur(10px);
        }

        .auth-overlay.active {
            display: flex;
        }

        .auth-box {
            background: rgba(20, 20, 35, 0.98);
            border: 1px solid rgba(0, 200, 81, 0.2);
            border-radius: 30px;
            padding: 50px 40px;
            max-width: 450px;
            width: 100%;
            backdrop-filter: blur(20px);
            box-shadow: 0 0 60px rgba(0, 200, 81, 0.1);
            animation: slideUp 0.5s ease;
        }

        @keyframes slideUp {
            from { opacity: 0; transform: translateY(40px); }
            to { opacity: 1; transform: translateY(0); }
        }

        .auth-box .logo {
            text-align: center;
            margin-bottom: 30px;
        }

        .auth-box .logo i {
            font-size: 3rem;
            background: linear-gradient(135deg, var(--primary), var(--primary-light));
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }

        .auth-box .logo h2 {
            font-size: 1.8rem;
            margin-top: 10px;
            background: linear-gradient(135deg, #fff 0%, var(--primary) 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }

        .auth-box .logo p {
            color: var(--text-secondary);
            font-size: 0.95rem;
        }

        .auth-box .input-group {
            display: flex;
            flex-direction: column;
            gap: 15px;
            margin-bottom: 20px;
        }

        .auth-box .input-field {
            background: rgba(0, 0, 0, 0.4);
            border: 1px solid var(--border-color);
            border-radius: 15px;
            padding: 16px 20px;
            font-size: 1rem;
            color: var(--text-primary);
            outline: none;
            transition: 0.3s;
            width: 100%;
        }

        .auth-box .input-field:focus {
            border-color: var(--primary);
            box-shadow: 0 0 0 4px rgba(0, 200, 81, 0.1);
        }

        .auth-box .input-field::placeholder {
            color: #555;
        }

        .auth-box .btn {
            padding: 16px;
            border: none;
            border-radius: 15px;
            font-size: 1rem;
            font-weight: 600;
            cursor: pointer;
            transition: 0.3s;
            width: 100%;
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 10px;
        }

        .auth-box .btn-primary {
            background: linear-gradient(135deg, var(--primary), var(--primary-dark));
            color: white;
            box-shadow: 0 8px 24px rgba(0, 200, 81, 0.3);
        }

        .auth-box .btn-primary:hover {
            transform: translateY(-2px);
            box-shadow: 0 12px 32px rgba(0, 200, 81, 0.5);
        }

        .auth-box .btn-success {
            background: linear-gradient(135deg, #00c851, #009944);
            color: white;
        }

        .auth-box .btn-success:hover {
            transform: translateY(-2px);
            box-shadow: 0 8px 24px rgba(0, 200, 81, 0.3);
        }

        .auth-box .auth-switch {
            text-align: center;
            margin-top: 15px;
            color: var(--text-secondary);
        }

        .auth-box .auth-switch a {
            color: var(--primary);
            text-decoration: none;
            font-weight: 600;
            cursor: pointer;
        }

        .auth-box .auth-switch a:hover {
            text-decoration: underline;
        }

        .auth-box .close-auth {
            position: absolute;
            top: 15px;
            left: 15px;
            background: none;
            border: none;
            color: var(--text-secondary);
            font-size: 1.5rem;
            cursor: pointer;
            transition: 0.3s;
        }

        .auth-box .close-auth:hover {
            color: var(--secondary);
            transform: rotate(90deg);
        }

        .auth-box {
            position: relative;
        }

        /* ===== شريط التنقل الجانبي (يظهر بعد تسجيل الدخول) ===== */
        .sidebar {
            position: fixed;
            top: 0;
            right: 0;
            width: 300px;
            height: 100vh;
            background: rgba(20, 20, 35, 0.98);
            backdrop-filter: blur(20px);
            border-left: 1px solid var(--border-color);
            padding: 20px 16px;
            transform: translateX(100%);
            transition: 0.4s cubic-bezier(0.4, 0, 0.2, 1);
            z-index: 1000;
            overflow-y: auto;
        }

        .sidebar.active {
            transform: translateX(0);
        }

        .sidebar::-webkit-scrollbar {
            width: 4px;
        }

        .sidebar::-webkit-scrollbar-thumb {
            background: var(--primary);
            border-radius: 10px;
        }

        .sidebar-header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 20px;
            padding-bottom: 15px;
            border-bottom: 1px solid var(--border-color);
        }

        .sidebar-header h3 {
            font-size: 1.1rem;
            color: var(--primary);
        }

        .close-sidebar {
            background: none;
            border: none;
            color: var(--text-secondary);
            font-size: 1.3rem;
            cursor: pointer;
            transition: 0.3s;
        }

        .close-sidebar:hover {
            color: var(--secondary);
            transform: rotate(90deg);
        }

        .sidebar-user {
            display: flex;
            align-items: center;
            gap: 12px;
            padding: 12px;
            background: var(--bg-card);
            border-radius: var(--radius);
            margin-bottom: 20px;
        }

        .sidebar-user .avatar {
            width: 45px;
            height: 45px;
            border-radius: 50%;
            background: linear-gradient(135deg, var(--primary), var(--primary-light));
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 1.3rem;
            font-weight: 700;
            color: white;
            flex-shrink: 0;
        }

        .sidebar-user .user-info h4 {
            font-size: 0.95rem;
            margin-bottom: 2px;
        }

        .sidebar-user .user-info p {
            font-size: 0.75rem;
            color: var(--text-secondary);
        }

        .sidebar-section-title {
            color: var(--text-secondary);
            font-size: 0.8rem;
            font-weight: 600;
            margin: 15px 0 8px 5px;
            display: flex;
            align-items: center;
            gap: 8px;
        }

        .sidebar-section-title i {
            color: var(--primary);
            font-size: 0.9rem;
        }

        .chat-list {
            list-style: none;
            padding: 0;
            max-height: 300px;
            overflow-y: auto;
        }

        .chat-list::-webkit-scrollbar {
            width: 3px;
        }

        .chat-list::-webkit-scrollbar-thumb {
            background: var(--primary);
            border-radius: 10px;
        }

        .chat-list li {
            padding: 10px 12px;
            margin-bottom: 4px;
            border-radius: 12px;
            cursor: pointer;
            transition: 0.3s;
            display: flex;
            align-items: center;
            justify-content: space-between;
            border: 1px solid transparent;
        }

        .chat-list li:hover {
            background: var(--bg-card);
            border-color: var(--border-color);
        }

        .chat-list li.active {
            background: rgba(0, 200, 81, 0.15);
            border-color: var(--primary);
        }

        .chat-list li .chat-info {
            flex: 1;
            overflow: hidden;
        }

        .chat-list li .chat-title {
            font-size: 0.9rem;
            color: var(--text-primary);
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }

        .chat-list li .chat-date {
            font-size: 0.7rem;
            color: var(--text-secondary);
        }

        .chat-list li .delete-chat {
            background: none;
            border: none;
            color: var(--text-secondary);
            cursor: pointer;
            padding: 4px 8px;
            border-radius: 8px;
            transition: 0.3s;
            font-size: 0.9rem;
        }

        .chat-list li .delete-chat:hover {
            color: #FF6584;
            background: rgba(255, 50, 50, 0.1);
        }

        .sidebar-menu {
            list-style: none;
            padding: 0;
            margin-top: 15px;
            border-top: 1px solid var(--border-color);
            padding-top: 15px;
        }

        .sidebar-menu li {
            margin-bottom: 4px;
        }

        .sidebar-menu a {
            display: flex;
            align-items: center;
            gap: 12px;
            padding: 12px 14px;
            color: var(--text-secondary);
            text-decoration: none;
            border-radius: 12px;
            transition: 0.3s;
            font-size: 0.9rem;
            cursor: pointer;
        }

        .sidebar-menu a:hover {
            background: var(--bg-card);
            color: var(--text-primary);
        }

        .sidebar-menu a i {
            width: 20px;
            color: var(--primary);
            font-size: 1rem;
        }

        .sidebar-menu a.active {
            background: var(--bg-card);
            color: var(--primary);
        }

        .sidebar-menu .logout-btn {
            color: #FF6584;
            margin-top: 10px;
            border-top: 1px solid var(--border-color);
            padding-top: 15px;
        }

        .sidebar-menu .logout-btn i {
            color: #FF6584;
        }

        /* ===== الزر لفتح القائمة الجانبية ===== */
        .menu-toggle {
            position: fixed;
            top: 20px;
            right: 20px;
            background: var(--bg-card);
            border: 1px solid var(--border-color);
            color: var(--text-primary);
            width: 50px;
            height: 50px;
            border-radius: 15px;
            font-size: 1.3rem;
            cursor: pointer;
            transition: 0.3s;
            z-index: 100;
            backdrop-filter: blur(10px);
            display: none;
            align-items: center;
            justify-content: center;
        }

        .menu-toggle:hover {
            background: var(--primary);
            transform: scale(1.05);
            box-shadow: 0 0 40px rgba(0, 200, 81, 0.2);
        }

        .menu-toggle.visible {
            display: flex;
        }

        /* ===== الحاوية الرئيسية (تظهر بعد تسجيل الدخول) ===== */
        .main-container {
            display: none;
            max-width: 1000px;
            margin: 0 auto;
            padding: 20px 20px 20px;
            height: 100vh;
            flex-direction: column;
        }

        .main-container.visible {
            display: flex;
        }

        .header {
            text-align: center;
            padding: 12px 0;
            flex-shrink: 0;
        }

        .header .logo {
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 12px;
        }

        .header .logo i {
            font-size: 2.2rem;
            background: linear-gradient(135deg, var(--primary), var(--primary-light));
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }

        .header h1 {
            font-size: 2rem;
            font-weight: 800;
            background: linear-gradient(135deg, #fff 0%, var(--primary) 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }

        .header p {
            color: var(--text-secondary);
            font-size: 0.9rem;
        }

        .chat-container {
            flex: 1;
            display: flex;
            flex-direction: column;
            background: var(--bg-card);
            border: 1px solid var(--border-color);
            border-radius: var(--radius);
            overflow: hidden;
            min-height: 0;
        }

        .chat-messages {
            flex: 1;
            overflow-y: auto;
            padding: 20px;
            display: flex;
            flex-direction: column;
            gap: 12px;
            min-height: 300px;
            max-height: calc(100vh - 280px);
        }

        .chat-messages::-webkit-scrollbar {
            width: 5px;
        }

        .chat-messages::-webkit-scrollbar-track {
            background: var(--bg-dark);
        }

        .chat-messages::-webkit-scrollbar-thumb {
            background: var(--primary);
            border-radius: 10px;
        }

        .message {
            max-width: 85%;
            padding: 14px 18px;
            border-radius: 16px;
            animation: fadeSlide 0.3s ease;
            line-height: 1.7;
            word-wrap: break-word;
            white-space: pre-wrap;
        }

        .message.user {
            align-self: flex-end;
            background: linear-gradient(135deg, var(--primary), var(--primary-dark));
            color: white;
            border-bottom-left-radius: 5px;
        }

        .message.bot {
            align-self: flex-start;
            background: rgba(255, 255, 255, 0.06);
            border: 1px solid var(--border-color);
            color: var(--text-primary);
            border-bottom-right-radius: 5px;
        }

        .message .message-time {
            font-size: 0.65rem;
            color: rgba(255, 255, 255, 0.4);
            margin-top: 6px;
            display: block;
        }

        .message.bot .message-time {
            color: rgba(255, 255, 255, 0.25);
        }

        .message .message-label {
            font-size: 0.7rem;
            font-weight: 700;
            margin-bottom: 4px;
            display: block;
        }

        .message.user .message-label {
            color: rgba(255, 255, 255, 0.6);
        }

        .message.bot .message-label {
            color: var(--primary);
        }

        .message img {
            max-width: 100%;
            max-height: 250px;
            border-radius: 10px;
            margin-top: 6px;
            border: 1px solid var(--border-color);
        }

        @keyframes fadeSlide {
            from { opacity: 0; transform: translateY(10px); }
            to { opacity: 1; transform: translateY(0); }
        }

        .typing-indicator {
            display: none;
            align-self: flex-start;
            padding: 10px 16px;
            background: rgba(255, 255, 255, 0.06);
            border: 1px solid var(--border-color);
            border-radius: 16px;
            border-bottom-right-radius: 5px;
            gap: 6px;
        }

        .typing-indicator.active {
            display: flex;
        }

        .typing-indicator span {
            width: 7px;
            height: 7px;
            background: var(--primary);
            border-radius: 50%;
            animation: typing 1.4s infinite;
        }

        .typing-indicator span:nth-child(2) { animation-delay: 0.2s; }
        .typing-indicator span:nth-child(3) { animation-delay: 0.4s; }

        @keyframes typing {
            0%, 60%, 100% { transform: translateY(0); opacity: 0.4; }
            30% { transform: translateY(-8px); opacity: 1; }
        }

        .chat-input-area {
            padding: 16px 20px;
            border-top: 1px solid var(--border-color);
            display: flex;
            flex-direction: column;
            gap: 10px;
            flex-shrink: 0;
            background: rgba(0, 0, 0, 0.2);
        }

        .chat-input-area .input-row {
            display: flex;
            gap: 10px;
            align-items: stretch;
        }

        .chat-input-area .input-field {
            flex: 1;
            background: rgba(0, 0, 0, 0.4);
            border: 1px solid var(--border-color);
            border-radius: 14px;
            padding: 16px 20px;
            font-size: 1.05rem;
            color: var(--text-primary);
            outline: none;
            transition: 0.3s;
            min-height: 65px;
            max-height: 180px;
            resize: vertical;
            line-height: 1.6;
        }

        .chat-input-area .input-field:focus {
            border-color: var(--primary);
            box-shadow: 0 0 0 4px rgba(0, 200, 81, 0.1);
        }

        .chat-input-area .input-field::placeholder {
            color: #555;
            font-size: 1rem;
        }

        .chat-input-area .btn {
            padding: 12px 20px;
            border: none;
            border-radius: 14px;
            font-size: 0.95rem;
            font-weight: 600;
            cursor: pointer;
            transition: 0.3s;
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 8px;
            flex-shrink: 0;
            min-width: 50px;
        }

        .chat-input-area .btn-primary {
            background: linear-gradient(135deg, var(--primary), var(--primary-dark));
            color: white;
            box-shadow: 0 6px 20px rgba(0, 200, 81, 0.25);
            min-width: 90px;
        }

        .chat-input-area .btn-primary:hover {
            transform: translateY(-2px);
            box-shadow: 0 10px 28px rgba(0, 200, 81, 0.4);
        }

        .chat-input-area .btn-secondary {
            background: var(--bg-card);
            color: var(--text-primary);
            border: 1px solid var(--border-color);
            min-width: 50px;
            font-size: 1.1rem;
        }

        .chat-input-area .btn-secondary:hover {
            border-color: var(--primary);
            background: rgba(0, 200, 81, 0.1);
        }

        .chat-input-area .btn:disabled {
            opacity: 0.5;
            cursor: not-allowed;
            transform: none !important;
        }

        .image-preview {
            display: none;
            padding: 10px;
            background: rgba(0, 0, 0, 0.3);
            border-radius: 12px;
            position: relative;
            width: 100%;
        }

        .image-preview.active {
            display: block;
        }

        .image-preview img {
            max-height: 130px;
            max-width: 100%;
            border-radius: 10px;
            display: block;
            margin: 0 auto;
        }

        .image-preview .remove-image {
            position: absolute;
            top: 5px;
            left: 5px;
            background: rgba(255, 50, 50, 0.8);
            border: none;
            color: white;
            border-radius: 50%;
            width: 28px;
            height: 28px;
            cursor: pointer;
            font-size: 0.9rem;
            display: flex;
            align-items: center;
            justify-content: center;
        }

        .image-preview .remove-image:hover {
            background: rgba(255, 0, 0, 0.9);
        }

        .image-preview .caption-input {
            width: 100%;
            margin-top: 8px;
            padding: 10px 14px;
            background: rgba(0, 0, 0, 0.4);
            border: 1px solid var(--border-color);
            border-radius: 10px;
            font-size: 0.95rem;
            color: var(--text-primary);
            outline: none;
            transition: 0.3s;
            min-height: 40px;
        }

        .image-preview .caption-input:focus {
            border-color: var(--primary);
            box-shadow: 0 0 0 4px rgba(0, 200, 81, 0.1);
        }

        .image-preview .caption-input::placeholder {
            color: #555;
        }

        /* ===== نافذة الإعدادات ===== */
        .settings-modal {
            display: none;
            position: fixed;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: rgba(0, 0, 0, 0.7);
            z-index: 2000;
            align-items: center;
            justify-content: center;
            padding: 20px;
        }

        .settings-modal.active {
            display: flex;
        }

        .settings-box {
            background: rgba(20, 20, 35, 0.98);
            border: 1px solid var(--border-color);
            border-radius: 24px;
            padding: 35px 30px;
            max-width: 500px;
            width: 100%;
            backdrop-filter: blur(20px);
            box-shadow: var(--shadow-glow);
            max-height: 90vh;
            overflow-y: auto;
        }

        .settings-box::-webkit-scrollbar {
            width: 4px;
        }

        .settings-box::-webkit-scrollbar-thumb {
            background: var(--primary);
            border-radius: 10px;
        }

        .settings-box .settings-header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 25px;
            padding-bottom: 15px;
            border-bottom: 1px solid var(--border-color);
        }

        .settings-box .settings-header h3 {
            font-size: 1.3rem;
            color: var(--text-primary);
        }

        .settings-box .settings-header h3 i {
            color: var(--primary);
            margin-left: 10px;
        }

        .settings-box .close-settings {
            background: none;
            border: none;
            color: var(--text-secondary);
            font-size: 1.5rem;
            cursor: pointer;
            transition: 0.3s;
        }

        .settings-box .close-settings:hover {
            color: var(--secondary);
            transform: rotate(90deg);
        }

        .settings-section {
            margin-bottom: 25px;
            padding-bottom: 20px;
            border-bottom: 1px solid var(--border-color);
        }

        .settings-section:last-child {
            border-bottom: none;
            margin-bottom: 0;
            padding-bottom: 0;
        }

        .settings-section .section-title {
            font-size: 0.95rem;
            font-weight: 700;
            color: var(--text-primary);
            margin-bottom: 15px;
            display: flex;
            align-items: center;
            gap: 10px;
        }

        .settings-section .section-title i {
            color: var(--primary);
        }

        .settings-box .input-group {
            display: flex;
            flex-direction: column;
            gap: 12px;
        }

        .settings-box .input-group label {
            color: var(--text-secondary);
            font-weight: 600;
            font-size: 0.85rem;
        }

        .settings-box .input-field {
            background: rgba(0, 0, 0, 0.4);
            border: 1px solid var(--border-color);
            border-radius: 12px;
            padding: 12px 16px;
            font-size: 0.95rem;
            color: var(--text-primary);
            outline: none;
            transition: 0.3s;
            width: 100%;
        }

        .settings-box .input-field:focus {
            border-color: var(--primary);
            box-shadow: 0 0 0 4px rgba(0, 200, 81, 0.1);
        }

        .settings-box .input-field:disabled {
            opacity: 0.5;
            cursor: not-allowed;
        }

        .settings-box .btn {
            padding: 12px;
            border: none;
            border-radius: 12px;
            font-size: 0.95rem;
            font-weight: 600;
            cursor: pointer;
            transition: 0.3s;
            width: 100%;
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 10px;
        }

        .settings-box .btn-primary {
            background: linear-gradient(135deg, var(--primary), var(--primary-dark));
            color: white;
            box-shadow: 0 6px 20px rgba(0, 200, 81, 0.25);
        }

        .settings-box .btn-primary:hover {
            transform: translateY(-2px);
            box-shadow: 0 10px 28px rgba(0, 200, 81, 0.4);
        }

        .settings-box .btn-danger {
            background: linear-gradient(135deg, #FF6584, #e74c3c);
            color: white;
            box-shadow: 0 6px 20px rgba(255, 50, 50, 0.2);
        }

        .settings-box .btn-danger:hover {
            transform: translateY(-2px);
            box-shadow: 0 10px 28px rgba(255, 50, 50, 0.3);
        }

        .settings-box .btn-success {
            background: linear-gradient(135deg, #00c851, #009944);
            color: white;
        }

        .settings-box .btn-success:hover {
            transform: translateY(-2px);
            box-shadow: 0 8px 24px rgba(0, 200, 81, 0.3);
        }

        .settings-box .btn-row {
            display: flex;
            gap: 10px;
        }

        .settings-box .btn-row .btn {
            flex: 1;
        }

        .settings-message {
            text-align: center;
            margin-top: 10px;
            font-size: 0.9rem;
            padding: 8px;
            border-radius: 8px;
        }

        .settings-message.success {
            color: #00c851;
            background: rgba(0, 200, 81, 0.1);
        }

        .settings-message.error {
            color: #FF6584;
            background: rgba(255, 50, 50, 0.1);
        }

        /* ===== التجاوب مع الشاشات ===== */
        @media (max-width: 768px) {
            .hero-logo h1 {
                font-size: 2.5rem;
            }
            .hero-logo .icon {
                font-size: 3.5rem;
            }
            .hero-logo .subtitle {
                font-size: 1rem;
            }
            .features-grid {
                grid-template-columns: repeat(2, 1fr);
                gap: 12px;
            }
            .feature-card {
                padding: 18px 14px;
            }
            .feature-card .icon {
                font-size: 1.8rem;
            }
            .hero-btn {
                padding: 15px 35px;
                font-size: 1.1rem;
            }
            .hero-stats {
                gap: 25px;
            }
            .stat-item .number {
                font-size: 1.5rem;
            }
            .auth-box {
                padding: 30px 20px;
            }
            .sidebar {
                width: 100%;
                padding: 16px;
            }
            .menu-toggle {
                top: 12px;
                right: 12px;
                width: 42px;
                height: 42px;
                font-size: 1.1rem;
            }
            .main-container {
                padding: 10px;
            }
            .chat-messages {
                padding: 12px;
                max-height: calc(100vh - 240px);
                min-height: 150px;
            }
            .message {
                max-width: 92%;
                padding: 10px 14px;
                font-size: 0.9rem;
            }
            .chat-input-area {
                padding: 10px 12px;
            }
            .chat-input-area .input-field {
                min-height: 55px;
                font-size: 0.95rem;
                padding: 12px 16px;
            }
            .chat-input-area .btn {
                padding: 10px 14px;
                font-size: 0.85rem;
                min-width: 45px;
            }
            .chat-input-area .btn-primary {
                min-width: 70px;
            }
            .settings-box {
                padding: 25px 20px;
            }
            .chat-list {
                max-height: 200px;
            }
        }

        @media (max-width: 480px) {
            .hero-logo h1 {
                font-size: 2rem;
            }
            .hero-logo .icon {
                font-size: 2.8rem;
            }
            .features-grid {
                grid-template-columns: 1fr;
            }
            .hero-btn {
                padding: 14px 28px;
                font-size: 1rem;
                width: 100%;
                justify-content: center;
            }
            .hero-stats {
                gap: 15px;
            }
            .stat-item .number {
                font-size: 1.2rem;
            }
            .header h1 {
                font-size: 1.2rem;
            }
            .message {
                max-width: 95%;
                padding: 8px 12px;
                font-size: 0.85rem;
            }
            .chat-messages {
                padding: 8px;
                max-height: calc(100vh - 200px);
                min-height: 120px;
            }
            .chat-input-area .input-field {
                min-height: 50px;
                font-size: 0.9rem;
                padding: 10px 14px;
            }
            .chat-input-area .btn {
                padding: 8px 10px;
                font-size: 0.8rem;
                min-width: 40px;
            }
            .chat-input-area .btn-primary {
                min-width: 60px;
                font-size: 0.8rem;
            }
            .chat-input-area .input-row {
                gap: 6px;
            }
        }

        ::-webkit-scrollbar {
            width: 5px;
        }
        ::-webkit-scrollbar-track {
            background: var(--bg-dark);
        }
        ::-webkit-scrollbar-thumb {
            background: var(--primary);
            border-radius: 10px;
        }
        ::-webkit-scrollbar-thumb:hover {
            background: var(--primary-dark);
        }
    </style>
</head>
<body>

    <!-- ===== الواجهة الترحيبية ===== -->
    <section class="hero-section" id="heroSection">
        <div class="hero-content">
            <div class="hero-logo">
                <i class="fas fa-robot icon"></i>
                <h1>Vex-Worm GPT</h1>
                <p class="subtitle">منصة الذكاء الاصطناعي المتطورة <span>|</span> اسأل وتعلم</p>
            </div>

            <!-- ===== المميزات ===== -->
            <div class="features-grid">
                <div class="feature-card">
                    <i class="fas fa-brain icon"></i>
                    <h4>ذكاء اصطناعي</h4>
                    <p>تقنية متطورة للرد على استفساراتك بذكاء</p>
                </div>
                <div class="feature-card">
                    <i class="fas fa-image icon"></i>
                    <h4>رفع الصور</h4>
                    <p>ارفع صورك وأضف لها نصاً أو بدون</p>
                </div>
                <div class="feature-card">
                    <i class="fas fa-history icon"></i>
                    <h4>حفظ المحادثات</h4>
                    <p>جميع محادثاتك محفوظة للرجوع إليها</p>
                </div>
                <div class="feature-card">
                    <i class="fas fa-key icon"></i>
                    <h4>API مخصص</h4>
                    <p>قم بتخصيص رابط API الخاص بك</p>
                </div>
                <div class="feature-card">
                    <i class="fas fa-lock icon"></i>
                    <h4>آمن ومحمي</h4>
                    <p>حسابك محمي بكلمة مرور قوية</p>
                </div>
                <div class="feature-card">
                    <i class="fas fa-mobile-alt icon"></i>
                    <h4>متجاوب بالكامل</h4>
                    <p>يعمل على جميع الأجهزة والهواتف</p>
                </div>
            </div>

            <!-- ===== زر ابدأ الآن ===== -->
            <button class="hero-btn" id="startBtn">
                <i class="fas fa-rocket"></i>
                ابدأ الآن
                <i class="fas fa-arrow-left"></i>
            </button>

            <!-- ===== إحصائيات ===== -->
            <div class="hero-stats">
                <div class="stat-item">
                    <span class="number">100%</span>
                    <span class="label">متاح مجاناً</span>
                </div>
                <div class="stat-item">
                    <span class="number">24/7</span>
                    <span class="label">دعم مستمر</span>
                </div>
                <div class="stat-item">
                    <span class="number">∞</span>
                    <span class="label">محادثات غير محدودة</span>
                </div>
            </div>
        </div>
    </section>

    <!-- ===== شاشة تسجيل الدخول ===== -->
    <div class="auth-overlay" id="authOverlay">
        <div class="auth-box">
            <button class="close-auth" id="closeAuth">✕</button>
            <div class="logo">
                <i class="fas fa-robot"></i>
                <h2>Vex-Worm GPT</h2>
                <p>سجل دخولك للاستمرار</p>
            </div>
            
            <div id="loginForm">
                <div class="input-group">
                    <input type="email" id="loginEmail" class="input-field" placeholder="البريد الإلكتروني" />
                    <input type="password" id="loginPassword" class="input-field" placeholder="كلمة المرور" />
                    <button class="btn btn-primary" id="loginBtn">
                        <i class="fas fa-sign-in-alt"></i> تسجيل الدخول
                    </button>
                    <div class="auth-switch">
                        ليس لديك حساب؟ <a id="showRegister">سجل الآن</a>
                    </div>
                </div>
            </div>

            <div id="registerForm" style="display: none;">
                <div class="input-group">
                    <input type="text" id="registerUsername" class="input-field" placeholder="اسم المستخدم" />
                    <input type="email" id="registerEmail" class="input-field" placeholder="البريد الإلكتروني" />
                    <input type="password" id="registerPassword" class="input-field" placeholder="كلمة المرور (6 أحرف على الأقل)" />
                    <button class="btn btn-success" id="registerBtn">
                        <i class="fas fa-user-plus"></i> إنشاء حساب
                    </button>
                    <div class="auth-switch">
                        لديك حساب؟ <a id="showLogin">تسجيل الدخول</a>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <!-- ===== زر فتح القائمة الجانبية ===== -->
    <button class="menu-toggle" id="menuToggle">
        <i class="fas fa-bars"></i>
    </button>

    <!-- ===== القائمة الجانبية ===== -->
    <div class="sidebar" id="sidebar">
        <div class="sidebar-header">
            <h3><i class="fas fa-list"></i> القائمة</h3>
            <button class="close-sidebar" id="closeSidebar">
                <i class="fas fa-times"></i>
            </button>
        </div>

        <div class="sidebar-user">
            <div class="avatar" id="userAvatar">👤</div>
            <div class="user-info">
                <h4 id="sidebarUsername">زائر</h4>
                <p id="sidebarEmail">غير مسجل</p>
            </div>
        </div>

        <div class="sidebar-section-title">
            <i class="fas fa-history"></i> المحادثات السابقة
        </div>
        <ul class="chat-list" id="chatList">
            <li style="color: var(--text-secondary); font-size: 0.85rem; padding: 10px;">
                لا توجد محادثات
            </li>
        </ul>

        <ul class="sidebar-menu">
            <li><a id="newChatBtn"><i class="fas fa-plus-circle"></i> محادثة جديدة</a></li>
            <li><a id="clearChatBtn"><i class="fas fa-trash-alt"></i> مسح المحادثة الحالية</a></li>
            <li><a id="settingsBtn"><i class="fas fa-cog"></i> الإعدادات</a></li>
            <li><a class="logout-btn" id="logoutBtn"><i class="fas fa-sign-out-alt"></i> تسجيل خروج</a></li>
        </ul>
    </div>

    <!-- ===== نافذة الإعدادات ===== -->
    <div class="settings-modal" id="settingsModal">
        <div class="settings-box">
            <div class="settings-header">
                <h3><i class="fas fa-cog"></i> الإعدادات</h3>
                <button class="close-settings" id="closeSettings">✕</button>
            </div>

            <div class="settings-section">
                <div class="section-title">
                    <i class="fas fa-key"></i> إدارة API Key
                </div>
                <div class="input-group">
                    <label>رابط API الحالي</label>
                    <input type="text" id="apiKeyInput" class="input-field" value="https://vex-worm.vercel.app/" disabled />
                    <div class="btn-row">
                        <button class="btn btn-primary" id="changeApiBtn">
                            <i class="fas fa-edit"></i> تغيير
                        </button>
                        <button class="btn btn-danger" id="resetApiBtn">
                            <i class="fas fa-undo"></i> إعادة تعيين
                        </button>
                    </div>
                    <div id="apiMessage" class="settings-message"></div>
                </div>
            </div>

            <div class="settings-section">
                <div class="section-title">
                    <i class="fas fa-lock"></i> تغيير كلمة المرور
                </div>
                <div class="input-group">
                    <label>كلمة المرور الحالية</label>
                    <input type="password" id="currentPassword" class="input-field" placeholder="أدخل كلمة المرور الحالية" />
                    <label>كلمة المرور الجديدة</label>
                    <input type="password" id="newPassword" class="input-field" placeholder="أدخل كلمة المرور الجديدة" />
                    <label>تأكيد كلمة المرور</label>
                    <input type="password" id="confirmPassword" class="input-field" placeholder="أعد كتابة كلمة المرور الجديدة" />
                    <button class="btn btn-success" id="changePasswordBtn">
                        <i class="fas fa-save"></i> تغيير كلمة المرور
                    </button>
                    <div id="passwordMessage" class="settings-message"></div>
                </div>
            </div>
        </div>
    </div>

    <!-- ===== الحاوية الرئيسية ===== -->
    <div class="main-container" id="mainApp">
        <div class="header">
            <div class="logo">
                <i class="fas fa-robot"></i>
                <h1>Vex-Worm GPT</h1>
            </div>
            <p>اسألني أي شيء وسأجيبك بذكاء</p>
        </div>

        <div class="chat-container">
            <div class="chat-messages" id="chatMessages">
                <div class="message bot">
                    <span class="message-label"><i class="fas fa-robot"></i> Vex-Worm</span>
                    مرحباً! أنا هنا لمساعدتك. اسألني أي شيء وسأجيبك بأفضل ما لدي.
                    <span class="message-time">الآن</span>
                </div>
            </div>

            <div class="typing-indicator" id="typingIndicator">
                <span></span><span></span><span></span>
            </div>

            <div class="image-preview" id="imagePreview">
                <button class="remove-image" id="removeImageBtn">✕</button>
                <img id="previewImage" src="" alt="معاينة الصورة" />
                <input type="text" id="imageCaption" class="caption-input" placeholder="📝 أضف نصاً للصورة (اختياري)" />
            </div>

            <div class="chat-input-area">
                <div class="input-row">
                    <textarea class="input-field" id="chatInput" placeholder="✏️ اكتب رسالتك هنا..." rows="2"></textarea>
                    <button class="btn btn-secondary" id="imageBtn" title="إرفاق صورة">
                        <i class="fas fa-image"></i>
                    </button>
                    <button class="btn btn-primary" id="sendBtn">
                        <i class="fas fa-paper-plane"></i> إرسال
                    </button>
                </div>
                <input type="file" id="imageInput" accept="image/*" style="display: none;" />
            </div>
        </div>
    </div>

    <script>
        // ===== بيانات المستخدم =====
        let currentUser = {{ user|tojson|safe if user else 'null' }};
        let messages = [];
        let isProcessing = false;
        let selectedImage = null;
        let imageData = null;
        let currentChatId = null;
        let chats = JSON.parse(localStorage.getItem('chats') || '{}');
        let apiKey = localStorage.getItem('apiKey') || 'https://vex-worm.vercel.app/';

        // ===== إظهار/إخفاء الواجهة الترحيبية =====
        function showHero(show) {
            document.getElementById('heroSection').style.display = show ? 'flex' : 'none';
        }

        // ===== إظهار/إخفاء شاشة تسجيل الدخول =====
        function toggleAuth(show) {
            document.getElementById('authOverlay').classList.toggle('active', show);
        }

        // ===== تحديث واجهة المستخدم =====
        function updateUI(user) {
            currentUser = user;
            const avatar = document.getElementById('userAvatar');
            const username = document.getElementById('sidebarUsername');
            const email = document.getElementById('sidebarEmail');
            
            if (user) {
                avatar.textContent = user.username.charAt(0).toUpperCase();
                username.textContent = user.username;
                email.textContent = user.email;
                showHero(false);
                document.getElementById('mainApp').classList.add('visible');
                document.getElementById('menuToggle').classList.add('visible');
                loadChats();
                toggleAuth(false);
                addMessage('👋 مرحباً بك ' + user.username + '!', false);
            } else {
                avatar.textContent = '👤';
                username.textContent = 'زائر';
                email.textContent = 'غير مسجل';
                showHero(true);
                document.getElementById('mainApp').classList.remove('visible');
                document.getElementById('menuToggle').classList.remove('visible');
                document.getElementById('sidebar').classList.remove('active');
            }
        }

        // ===== إضافة رسالة للمحادثة =====
        function addMessage(text, isUser = false, image = null) {
            const container = document.getElementById('chatMessages');
            const div = document.createElement('div');
            div.className = `message ${isUser ? 'user' : 'bot'}`;
            
            const label = document.createElement('span');
            label.className = 'message-label';
            label.innerHTML = isUser ? '<i class="fas fa-user"></i> أنت' : '<i class="fas fa-robot"></i> Vex-Worm';
            
            const textNode = document.createTextNode(text || '');
            const time = document.createElement('span');
            time.className = 'message-time';
            time.textContent = new Date().toLocaleTimeString('ar-EG');
            
            div.appendChild(label);
            if (text) div.appendChild(textNode);
            if (image) {
                const img = document.createElement('img');
                img.src = image;
                img.alt = 'صورة مرفقة';
                div.appendChild(img);
            }
            div.appendChild(time);
            container.appendChild(div);
            container.scrollTop = container.scrollHeight;
            
            messages.push({ text, isUser, time: new Date().toISOString(), image });
            saveCurrentChat();
        }

        // ===== حفظ المحادثة الحالية =====
        function saveCurrentChat() {
            if (!currentUser) return;
            if (!currentChatId) {
                currentChatId = 'chat_' + Date.now();
            }
            const chatData = {
                id: currentChatId,
                title: messages.length > 0 ? (messages[0]?.text?.substring(0, 30) || 'محادثة جديدة') : 'محادثة جديدة',
                messages: messages,
                date: new Date().toISOString()
            };
            chats[currentChatId] = chatData;
            localStorage.setItem('chats', JSON.stringify(chats));
            loadChats();
        }

        // ===== تحميل المحادثات =====
        function loadChats() {
            const chatList = document.getElementById('chatList');
            const chatIds = Object.keys(chats);
            
            if (chatIds.length === 0) {
                chatList.innerHTML = '<li style="color: var(--text-secondary); font-size: 0.85rem; padding: 10px;">لا توجد محادثات</li>';
                return;
            }

            chatList.innerHTML = chatIds.map(id => {
                const chat = chats[id];
                return `
                    <li class="${currentChatId === id ? 'active' : ''}" data-chat-id="${id}">
                        <div class="chat-info">
                            <div class="chat-title">${chat.title || 'محادثة'}</div>
                            <div class="chat-date">${new Date(chat.date).toLocaleDateString('ar-EG')}</div>
                        </div>
                        <button class="delete-chat" data-chat-id="${id}"><i class="fas fa-times"></i></button>
                    </li>
                `;
            }).join('');

            chatList.querySelectorAll('li[data-chat-id]').forEach(item => {
                item.addEventListener('click', function(e) {
                    if (e.target.closest('.delete-chat')) return;
                    const id = this.dataset.chatId;
                    loadChat(id);
                });
            });

            chatList.querySelectorAll('.delete-chat').forEach(btn => {
                btn.addEventListener('click', function(e) {
                    e.stopPropagation();
                    const id = this.dataset.chatId;
                    deleteChat(id);
                });
            });
        }

        // ===== تحميل محادثة محددة =====
        function loadChat(chatId) {
            if (!chats[chatId]) return;
            currentChatId = chatId;
            messages = chats[chatId].messages || [];
            
            const container = document.getElementById('chatMessages');
            container.innerHTML = '';
            
            if (messages.length === 0) {
                addMessage('محادثة فارغة. ابدأ بالكتابة!', false);
            } else {
                messages.forEach(msg => {
                    const div = document.createElement('div');
                    div.className = `message ${msg.isUser ? 'user' : 'bot'}`;
                    
                    const label = document.createElement('span');
                    label.className = 'message-label';
                    label.innerHTML = msg.isUser ? '<i class="fas fa-user"></i> أنت' : '<i class="fas fa-robot"></i> Vex-Worm';
                    
                    const textNode = document.createTextNode(msg.text || '');
                    const time = document.createElement('span');
                    time.className = 'message-time';
                    time.textContent = new Date(msg.time).toLocaleTimeString('ar-EG');
                    
                    div.appendChild(label);
                    if (msg.text) div.appendChild(textNode);
                    if (msg.image) {
                        const img = document.createElement('img');
                        img.src = msg.image;
                        img.alt = 'صورة مرفقة';
                        div.appendChild(img);
                    }
                    div.appendChild(time);
                    container.appendChild(div);
                });
                container.scrollTop = container.scrollHeight;
            }
            
            loadChats();
            document.getElementById('sidebar').classList.remove('active');
        }

        // ===== حذف محادثة كاملة =====
        function deleteChat(chatId) {
            if (!confirm('⚠️ هل تريد حذف هذه المحادثة بالكامل؟')) return;
            delete chats[chatId];
            localStorage.setItem('chats', JSON.stringify(chats));
            if (currentChatId === chatId) {
                currentChatId = null;
                messages = [];
                document.getElementById('chatMessages').innerHTML = '';
                addMessage('🗑️ تم حذف المحادثة بالكامل.', false);
            }
            loadChats();
        }

        // ===== محادثة جديدة =====
        function newChat() {
            currentChatId = 'chat_' + Date.now();
            messages = [];
            document.getElementById('chatMessages').innerHTML = '';
            addMessage('📝 محادثة جديدة! ابدأ بكتابة رسالتك.', false);
            clearImagePreview();
            loadChats();
            document.getElementById('sidebar').classList.remove('active');
        }

        // ===== مسح المحادثة الحالية =====
        function clearCurrentChat() {
            if (!currentChatId) {
                newChat();
                return;
            }
            if (!confirm('هل تريد مسح جميع رسائل هذه المحادثة؟')) return;
            messages = [];
            document.getElementById('chatMessages').innerHTML = '';
            addMessage('تم مسح الرسائل. ابدأ من جديد!', false);
            saveCurrentChat();
        }

        // ===== إظهار/إخفاء مؤشر الكتابة =====
        function setTyping(typing) {
            document.getElementById('typingIndicator').classList.toggle('active', typing);
        }

        // ===== إرسال الرسالة =====
        async function sendMessage() {
            if (isProcessing) return;
            
            const input = document.getElementById('chatInput');
            const text = input.value.trim();
            const caption = document.getElementById('imageCaption').value.trim();
            
            if (!text && !selectedImage) return;
            
            input.value = '';
            input.style.height = 'auto';
            
            let messageText = text;
            if (caption && selectedImage) {
                messageText = text ? `${text}\n📷 ${caption}` : `📷 ${caption}`;
            }
            
            if (selectedImage) {
                addMessage(messageText || '📷 صورة', true, imageData);
                addMessage(`✅ تم رفع الصورة بنجاح${caption ? ' مع النص: ' + caption : ''}`, false);
                clearImagePreview();
            } else if (text) {
                addMessage(text, true);
            }
            
            setTyping(true);
            isProcessing = true;
            document.getElementById('sendBtn').disabled = true;
            
            try {
                const promptText = selectedImage ? 
                    (caption ? `[صورة] ${caption}` : '[صورة]') : 
                    text;
                
                const response = await fetch('/api/call', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ prompt: promptText, api_url: apiKey })
                });
                
                const data = await response.json();
                setTyping(false);
                
                if (data.success) {
                    addMessage(data.answer || 'لا يوجد رد', false);
                } else {
                    addMessage(data.answer || 'حدث خطأ', false);
                }
            } catch (error) {
                setTyping(false);
                addMessage(`❌ خطأ: ${error.message}`, false);
            }
            
            isProcessing = false;
            document.getElementById('sendBtn').disabled = false;
            document.getElementById('chatInput').focus();
        }

        // ===== تنظيف معاينة الصورة =====
        function clearImagePreview() {
            selectedImage = null;
            imageData = null;
            document.getElementById('imagePreview').classList.remove('active');
            document.getElementById('imageInput').value = '';
            document.getElementById('imageCaption').value = '';
        }

        // ===== أحداث =====
        document.getElementById('chatInput').addEventListener('keydown', function(e) {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                sendMessage();
            }
        });

        document.getElementById('chatInput').addEventListener('input', function() {
            this.style.height = 'auto';
            this.style.height = Math.min(this.scrollHeight, 180) + 'px';
        });

        document.getElementById('sendBtn').addEventListener('click', sendMessage);
        document.getElementById('newChatBtn').addEventListener('click', newChat);
        document.getElementById('clearChatBtn').addEventListener('click', clearCurrentChat);

        // ===== رفع الصورة =====
        document.getElementById('imageBtn').addEventListener('click', function() {
            document.getElementById('imageInput').click();
        });

        document.getElementById('imageInput').addEventListener('change', function(e) {
            const file = e.target.files[0];
            if (!file) return;
            if (!file.type.startsWith('image/')) {
                alert('⚠️ يرجى اختيار ملف صورة فقط');
                return;
            }
            const reader = new FileReader();
            reader.onload = function(event) {
                imageData = event.target.result;
                selectedImage = file;
                document.getElementById('previewImage').src = imageData;
                document.getElementById('imagePreview').classList.add('active');
            };
            reader.readAsDataURL(file);
        });

        document.getElementById('removeImageBtn').addEventListener('click', clearImagePreview);

        // ===== القائمة الجانبية =====
        document.getElementById('menuToggle').addEventListener('click', function() {
            document.getElementById('sidebar').classList.toggle('active');
        });

        document.getElementById('closeSidebar').addEventListener('click', function() {
            document.getElementById('sidebar').classList.remove('active');
        });

        // ===== الإعدادات =====
        document.getElementById('settingsBtn').addEventListener('click', function() {
            document.getElementById('settingsModal').classList.add('active');
            document.getElementById('sidebar').classList.remove('active');
            document.getElementById('apiMessage').textContent = '';
            document.getElementById('passwordMessage').textContent = '';
            document.getElementById('apiKeyInput').value = apiKey;
            document.getElementById('currentPassword').value = '';
            document.getElementById('newPassword').value = '';
            document.getElementById('confirmPassword').value = '';
        });

        document.getElementById('closeSettings').addEventListener('click', function() {
            document.getElementById('settingsModal').classList.remove('active');
        });

        document.getElementById('settingsModal').addEventListener('click', function(e) {
            if (e.target === this) {
                this.classList.remove('active');
            }
        });

        // ===== تغيير API Key =====
        document.getElementById('changeApiBtn').addEventListener('click', function() {
            const input = document.getElementById('apiKeyInput');
            const msg = document.getElementById('apiMessage');
            
            if (input.disabled) {
                input.disabled = false;
                input.focus();
                this.innerHTML = '<i class="fas fa-save"></i> حفظ';
                msg.textContent = '✏️ قم بتعديل الرابط ثم اضغط حفظ';
                msg.className = 'settings-message';
                return;
            }
            
            const newUrl = input.value.trim();
            if (!newUrl) {
                msg.textContent = '⚠️ الرابط لا يمكن أن يكون فارغاً';
                msg.className = 'settings-message error';
                return;
            }
            
            if (!newUrl.startsWith('http://') && !newUrl.startsWith('https://')) {
                msg.textContent = '⚠️ يجب أن يبدأ الرابط بـ http:// أو https://';
                msg.className = 'settings-message error';
                return;
            }
            
            apiKey = newUrl;
            localStorage.setItem('apiKey', apiKey);
            input.disabled = true;
            this.innerHTML = '<i class="fas fa-edit"></i> تغيير';
            msg.textContent = '✅ تم تحديث رابط API بنجاح';
            msg.className = 'settings-message success';
            
            setTimeout(() => {
                msg.textContent = '';
                msg.className = 'settings-message';
            }, 3000);
        });

        // ===== إعادة تعيين API Key =====
        document.getElementById('resetApiBtn').addEventListener('click', function() {
            const msg = document.getElementById('apiMessage');
            if (!confirm('⚠️ هل تريد إعادة تعيين رابط API إلى الرابط الافتراضي؟')) return;
            
            apiKey = 'https://vex-worm.vercel.app/';
            localStorage.setItem('apiKey', apiKey);
            document.getElementById('apiKeyInput').value = apiKey;
            document.getElementById('apiKeyInput').disabled = true;
            document.getElementById('changeApiBtn').innerHTML = '<i class="fas fa-edit"></i> تغيير';
            msg.textContent = '✅ تم إعادة تعيين الرابط إلى الرابط الافتراضي';
            msg.className = 'settings-message success';
            
            setTimeout(() => {
                msg.textContent = '';
                msg.className = 'settings-message';
            }, 3000);
        });

        // ===== تغيير كلمة المرور =====
        document.getElementById('changePasswordBtn').addEventListener('click', async function() {
            const current = document.getElementById('currentPassword').value.trim();
            const newPass = document.getElementById('newPassword').value.trim();
            const confirm = document.getElementById('confirmPassword').value.trim();
            const msg = document.getElementById('passwordMessage');
            
            if (!current || !newPass || !confirm) {
                msg.textContent = '⚠️ يرجى ملء جميع الحقول';
                msg.className = 'settings-message error';
                return;
            }
            
            if (newPass !== confirm) {
                msg.textContent = '⚠️ كلمة المرور الجديدة وتأكيدها غير متطابقين';
                msg.className = 'settings-message error';
                return;
            }
            
            if (newPass.length < 6) {
                msg.textContent = '⚠️ كلمة المرور يجب أن تكون 6 أحرف على الأقل';
                msg.className = 'settings-message error';
                return;
            }
            
            try {
                const response = await fetch('/api/change-password', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ current_password: current, new_password: newPass })
                });
                const data = await response.json();
                if (data.success) {
                    msg.textContent = '✅ تم تغيير كلمة المرور بنجاح';
                    msg.className = 'settings-message success';
                    document.getElementById('currentPassword').value = '';
                    document.getElementById('newPassword').value = '';
                    document.getElementById('confirmPassword').value = '';
                    setTimeout(() => {
                        document.getElementById('settingsModal').classList.remove('active');
                    }, 2000);
                } else {
                    msg.textContent = '❌ ' + data.message;
                    msg.className = 'settings-message error';
                }
            } catch (error) {
                msg.textContent = '❌ خطأ: ' + error.message;
                msg.className = 'settings-message error';
            }
        });

        // ===== أحداث الواجهة الترحيبية =====
        document.getElementById('startBtn').addEventListener('click', function() {
            if (currentUser) {
                // مستخدم مسجل دخول
                showHero(false);
                document.getElementById('mainApp').classList.add('visible');
                document.getElementById('menuToggle').classList.add('visible');
            } else {
                // عرض شاشة تسجيل الدخول
                toggleAuth(true);
            }
        });

        document.getElementById('closeAuth').addEventListener('click', function() {
            toggleAuth(false);
        });

        document.getElementById('authOverlay').addEventListener('click', function(e) {
            if (e.target === this) {
                toggleAuth(false);
            }
        });

        // ===== تسجيل الدخول =====
        document.getElementById('loginBtn').addEventListener('click', async function() {
            const email = document.getElementById('loginEmail').value.trim();
            const password = document.getElementById('loginPassword').value.trim();
            if (!email || !password) {
                alert('⚠️ يرجى ملء جميع الحقول');
                return;
            }
            try {
                const response = await fetch('/api/login', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ email, password })
                });
                const data = await response.json();
                if (data.success) {
                    updateUI(data.user);
                } else {
                    alert(`❌ ${data.message}`);
                }
            } catch (error) {
                alert(`❌ خطأ: ${error.message}`);
            }
        });

        // ===== التسجيل =====
        document.getElementById('registerBtn').addEventListener('click', async function() {
            const username = document.getElementById('registerUsername').value.trim();
            const email = document.getElementById('registerEmail').value.trim();
            const password = document.getElementById('registerPassword').value.trim();
            if (!username || !email || !password) {
                alert('⚠️ يرجى ملء جميع الحقول');
                return;
            }
            if (password.length < 6) {
                alert('⚠️ كلمة المرور يجب أن تكون 6 أحرف على الأقل');
                return;
            }
            try {
                const response = await fetch('/api/register', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ username, email, password })
                });
                const data = await response.json();
                if (data.success) {
                    updateUI(data.user);
                } else {
                    alert(`❌ ${data.message}`);
                }
            } catch (error) {
                alert(`❌ خطأ: ${error.message}`);
            }
        });

        // ===== تبديل بين تسجيل الدخول والتسجيل =====
        document.getElementById('showRegister').addEventListener('click', function(e) {
            e.preventDefault();
            document.getElementById('loginForm').style.display = 'none';
            document.getElementById('registerForm').style.display = 'block';
        });

        document.getElementById('showLogin').addEventListener('click', function(e) {
            e.preventDefault();
            document.getElementById('loginForm').style.display = 'block';
            document.getElementById('registerForm').style.display = 'none';
        });

        // ===== تسجيل الخروج =====
        document.getElementById('logoutBtn').addEventListener('click', async function(e) {
            e.preventDefault();
            try {
                const response = await fetch('/api/logout', { method: 'POST' });
                const data = await response.json();
                if (data.success) {
                    updateUI(null);
                    document.getElementById('loginEmail').value = '';
                    document.getElementById('loginPassword').value = '';
                    document.getElementById('registerUsername').value = '';
                    document.getElementById('registerEmail').value = '';
                    document.getElementById('registerPassword').value = '';
                    document.getElementById('sidebar').classList.remove('active');
                    // العودة للواجهة الترحيبية
                    showHero(true);
                    document.getElementById('mainApp').classList.remove('visible');
                    document.getElementById('menuToggle').classList.remove('visible');
                }
            } catch (error) {
                alert(`❌ خطأ: ${error.message}`);
            }
        });

        // ===== تهيئة التطبيق =====
        const savedApiKey = localStorage.getItem('apiKey');
        if (savedApiKey) {
            apiKey = savedApiKey;
        }

        if (currentUser) {
            updateUI(currentUser);
        } else {
            showHero(true);
            document.getElementById('mainApp').classList.remove('visible');
            document.getElementById('menuToggle').classList.remove('visible');
        }
    </script>
</body>
</html>
'''

# ===== مسارات API =====

@app.route('/')
def index():
    user = session.get('user')
    return render_template_string(HTML_TEMPLATE, user=user)

@app.route('/api/call', methods=['POST'])
def call_api():
    try:
        data = request.get_json()
        prompt = data.get('prompt', '').strip()
        api_url = data.get('api_url', 'https://vex-worm.vercel.app/')
        
        if not prompt:
            return jsonify({
                'success': False,
                'answer': '⚠️ النص فارغ',
                'status_code': 400
            })
        
        if '?' in api_url:
            full_url = api_url + '&prompt=' + requests.utils.quote(prompt)
        else:
            full_url = api_url + '?prompt=' + requests.utils.quote(prompt)
        
        try:
            response = requests.get(full_url, timeout=15)
            
            if response.status_code == 200:
                try:
                    api_data = response.json()
                    answer = api_data.get('answer', response.text)
                    success = api_data.get('success', True)
                except:
                    answer = response.text
                    success = True
                
                return jsonify({
                    'success': success,
                    'answer': answer,
                    'status_code': response.status_code
                })
            else:
                return jsonify({
                    'success': False,
                    'answer': f'❌ خطأ {response.status_code}: {response.text[:200]}',
                    'status_code': response.status_code
                })
                
        except requests.exceptions.Timeout:
            return jsonify({
                'success': False,
                'answer': '❌ انتهى الوقت - الـ API لم يستجب خلال 15 ثانية',
                'status_code': 408
            })
        except requests.exceptions.ConnectionError:
            return jsonify({
                'success': False,
                'answer': '❌ مشكلة في الاتصال بالإنترنت أو الـ API غير متاح',
                'status_code': 503
            })
        except Exception as e:
            return jsonify({
                'success': False,
                'answer': f'❌ خطأ: {str(e)}',
                'status_code': 500
            })
            
    except Exception as e:
        return jsonify({
            'success': False,
            'answer': f'❌ خطأ في الخادم: {str(e)}',
            'status_code': 500
        })

@app.route('/api/register', methods=['POST'])
def register():
    data = request.get_json()
    username = data.get('username', '').strip()
    email = data.get('email', '').strip().lower()
    password = data.get('password', '').strip()
    
    if not all([username, email, password]):
        return jsonify({'success': False, 'message': 'جميع الحقول مطلوبة'})
    
    if len(password) < 6:
        return jsonify({'success': False, 'message': 'كلمة المرور يجب أن تكون 6 أحرف على الأقل'})
    
    if email in USERS_DB:
        return jsonify({'success': False, 'message': 'البريد الإلكتروني مسجل بالفعل'})
    
    user_id = secrets.token_hex(8)
    USERS_DB[email] = {
        'id': user_id,
        'username': username,
        'email': email,
        'password': hash_password(password),
        'created_at': datetime.now().isoformat(),
        'is_admin': len(USERS_DB) == 0
    }
    
    session['user'] = {
        'id': user_id,
        'username': username,
        'email': email,
        'is_admin': USERS_DB[email]['is_admin']
    }
    
    return jsonify({
        'success': True,
        'user': session['user'],
        'message': 'تم إنشاء الحساب بنجاح'
    })

@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json()
    email = data.get('email', '').strip().lower()
    password = data.get('password', '').strip()
    
    if not all([email, password]):
        return jsonify({'success': False, 'message': 'جميع الحقول مطلوبة'})
    
    if email not in USERS_DB:
        return jsonify({'success': False, 'message': 'البريد الإلكتروني غير مسجل'})
    
    if USERS_DB[email]['password'] != hash_password(password):
        return jsonify({'success': False, 'message': 'كلمة المرور غير صحيحة'})
    
    user = USERS_DB[email]
    session['user'] = {
        'id': user['id'],
        'username': user['username'],
        'email': user['email'],
        'is_admin': user['is_admin']
    }
    
    return jsonify({
        'success': True,
        'user': session['user'],
        'message': 'تم تسجيل الدخول بنجاح'
    })

@app.route('/api/logout', methods=['POST'])
def logout():
    session.pop('user', None)
    return jsonify({'success': True, 'message': 'تم تسجيل الخروج'})

@app.route('/api/change-password', methods=['POST'])
def change_password():
    if 'user' not in session:
        return jsonify({'success': False, 'message': 'يجب تسجيل الدخول أولاً'})
    
    data = request.get_json()
    current_password = data.get('current_password', '').strip()
    new_password = data.get('new_password', '').strip()
    
    email = session['user']['email']
    
    if USERS_DB[email]['password'] != hash_password(current_password):
        return jsonify({'success': False, 'message': 'كلمة المرور الحالية غير صحيحة'})
    
    if len(new_password) < 6:
        return jsonify({'success': False, 'message': 'كلمة المرور الجديدة يجب أن تكون 6 أحرف على الأقل'})
    
    USERS_DB[email]['password'] = hash_password(new_password)
    return jsonify({'success': True, 'message': 'تم تغيير كلمة المرور بنجاح'})

# ===== تشغيل التطبيق =====
if __name__ == '__main__':
    print("\n" + "=" * 60)
    print("🚀 تشغيل خادم Vex-Worm GPT - النسخة النهائية")
    print("=" * 60)
    print("📡 الخادم يعمل على: http://127.0.0.1:5000")
    print("🌐 افتح الرابط في المتصفح")
    print("🎨 واجهة ترحيبية باللون الأخضر على الأسود")
    print("🔘 زر 'ابدأ الآن' للدخول")
    print("🔒 يجب تسجيل الدخول أولاً للدخول للموقع")
    print("📝 حقل الكتابة كبير ومريح")
    print("📋 المحادثات السابقة محفوظة في القائمة الجانبية")
    print("⚙️ الإعدادات: تغيير API Key + تغيير كلمة المرور")
    print("🗑️ حذف المحادثة بالكامل من القائمة الجانبية")
    print("👤 المستخدم الأول يسجل كـ Admin تلقائياً")
    print("📱 متجاوب بالكامل مع جميع الأجهزة")
    print("⌨️  اضغط Ctrl+C لإيقاف الخادم")
    print("=" * 60 + "\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000)