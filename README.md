# Content Factory — AI-Powered Video Production Pipeline

Content Factory is an AI-powered backend system designed to transform content ideas into publication-ready videos through a structured, observable, and human-supervised production pipeline.

The system combines cloud-based AI services, local large language models, text-to-speech technology, and automated media processing within a unified backend architecture.

## Overview

The primary goal of this project is to automate repetitive content production tasks while maintaining human control over the creative process.

Rather than treating video generation as a single AI request, Content Factory manages it as a multi-stage workflow where individual production stages can be tracked, reviewed, and controlled.

## Key Features

- **AI Content Generation:** Generate textual content and video scripts using OpenAI API and local LLMs.
- **Human-in-the-Loop:** Incorporate human review and approval into the automated production workflow.
- **Text-to-Speech:** Convert generated scripts into natural-sounding audio using ElevenLabs.
- **Automated Media Processing:** Generate MP3 audio and MP4 video outputs using FFmpeg.
- **Workflow Orchestration:** Coordinate multiple content production stages within a single pipeline.
- **Status Tracking:** Monitor the progress and current state of the production process.
- **Process Visibility:** Observe individual stages instead of relying on a black-box generation process.
- **Hybrid AI Integration:** Combine cloud-based AI services with locally hosted language models.
- **Media Storage:** Manage generated media assets through object storage.

## Production Pipeline

The conceptual workflow follows these stages:

1. Content Idea
2. AI Content and Script Generation
3. Human Review and Approval
4. Text-to-Speech Generation
5. MP3 Audio Processing
6. MP4 Video Rendering
7. Publication-Ready Video

Each stage represents a distinct responsibility within the overall production workflow.

## Technology Stack

| Technology | Responsibility |
|---|---|
| Python | Core application development |
| Django | Backend framework |
| PostgreSQL | Persistent data storage |
| OpenAI API | AI-powered content generation |
| Local LLMs | Local content generation |
| ElevenLabs | Text-to-speech generation |
| FFmpeg | Audio and video processing |
| MinIO | Media and object storage |
| Docker | Containerization |

## Engineering Focus

This project explores several backend engineering challenges:

- Multi-stage workflow orchestration
- State-based process management
- Third-party AI service integration
- Human-supervised automation
- Audio and video processing
- Media asset management
- Separation of application responsibilities
- Visibility into AI-driven production processes

## Design Philosophy

Automation should reduce repetitive work without removing human responsibility.

Content Factory is designed around the principle that AI-generated content should remain observable, controllable, and reviewable throughout its lifecycle.

The objective is not simply to generate videos, but to build a structured production system that combines artificial intelligence with traditional software engineering.

## Use Cases

- Automated educational video production
- Social media content creation
- AI-assisted storytelling
- Narrated informational videos
- Repeatable digital content production workflows

## Project Status

This repository is maintained as a software engineering portfolio project.

It is not currently deployed as a live production service.

## Security

External service credentials and sensitive configuration should be provided through environment variables.

Real API keys, production credentials, and private configuration files should never be committed to version control.

---

Built to explore the intersection of backend engineering, artificial intelligence, workflow orchestration, and automated media production.
