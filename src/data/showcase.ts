import type { ImageMetadata } from "astro";
import Porto1Thumbnail from "../assets/Prtfl1/Thumbnail.webp";
import Porto2Thumbnail from "../assets/Prtfl2/Thumbnail.webp";
import ArchipelagoThumbnail from "../assets/Archipelago/Thumbnail.jpg";
import BanyuwangiThumbnail from "../assets/Banyuwangi/Thumbnail.jpg";
import RunutThumbnail from "../assets/Runut/Thumbnail.jpg";
import VisitBrosemThumbnail from "../assets/VisitBrosem/Thumbnail.jpg";

export interface ShowcaseProject {
  slug: string;
  title: string;
  thumbnail: ImageMetadata;
  tags: string[];
}

// Newest first.
export const projects: ShowcaseProject[] = [
  {
    slug: "runut",
    title: "Runut — One Label, Traced to the Finished Order",
    thumbnail: RunutThumbnail,
    tags: ["Motion Website", "Product Page", "Astro", "Vanilla JS"],
  },
  {
    slug: "archipelago-of-dreams",
    title: "Archipelago of Dreams — Seven Worlds in the Clouds",
    thumbnail: ArchipelagoThumbnail,
    tags: ["Motion Website", "Travel", "Astro", "Three.js"],
  },
  {
    slug: "banyuwangi",
    title: "Banyuwangi — From Fire to Sea",
    thumbnail: BanyuwangiThumbnail,
    tags: ["Motion Website", "Travel", "Astro", "Vanilla JS"],
  },
  {
    slug: "visit-brosem",
    title: "Visit Bromo Semeru — A Cinematic Journey Through Bromo Tengger Semeru",
    thumbnail: VisitBrosemThumbnail,
    tags: ["Motion Website", "Travel", "Astro", "GSAP"],
  },
  {
    slug: "smg-wo",
    title: "Semarang Wedding Organizer",
    thumbnail: Porto2Thumbnail,
    tags: ["Landing Page", "Wedding Organizer"],
  },
  {
    slug: "porto-1",
    title: "Modern Product Launch",
    thumbnail: Porto1Thumbnail,
    tags: ["Landing Page", "Product Launch"],
  },
];
