// Privacy policy and terms, in both languages. Keep the two versions in sync.
import type { Lang } from './strings'

export interface LegalSection {
  title: string
  paragraphs: string[]
}

export interface LegalDocument {
  title: string
  updated: string
  intro: string
  sections: LegalSection[]
}

export type LegalKind = 'privacy' | 'terms'

const SITE = 'recall.cod-alchemists.dev'

const privacyEn: LegalDocument = {
  title: 'Privacy policy',
  updated: 'Last updated 1 December 2026',
  intro: `This policy explains what Recall (${SITE}) collects when you connect your inbox, how it is used and how to remove it.`,
  sections: [
    {
      title: 'What we collect',
      paragraphs: [
        'Your Google profile: your name, email address and profile picture, used to create your account.',
        'From the inboxes you connect, with read-only access: message subjects, senders, dates and bodies, the text inside attachments, and the links in your messages.',
        'Your questions to Recall and its answers, so your conversation history is available to you.',
      ],
    },
    {
      title: 'How we use it',
      paragraphs: [
        'Only to answer your questions and show where each answer came from. To make your email searchable, Recall turns text into numeric representations (embeddings) stored with your account.',
        'We do not sell your data, use it for advertising, or use your email to train AI models.',
      ],
    },
    {
      title: 'Services that process your data',
      paragraphs: [
        'To read your inbox we use the Gmail API with read-only permission. Recall cannot send, delete or move your email.',
        'To build embeddings and write answers, the relevant text is sent to Google Gemini and, when enabled, OpenRouter. They process it to return a result to Recall.',
      ],
    },
    {
      title: 'Google user data',
      paragraphs: [
        "Recall's use and transfer of information received from Google APIs adheres to the Google API Services User Data Policy, including the Limited Use requirements.",
      ],
    },
    {
      title: 'Storage and security',
      paragraphs: [
        'Your data is stored in our database on our own server and is only reachable by the Recall service. Connections to Recall use HTTPS, and sign-in sessions use secure, HTTP-only cookies.',
      ],
    },
    {
      title: 'Your choices',
      paragraphs: [
        'You can pause or disconnect an inbox at any time from Recall, and revoke access from your Google account settings.',
        'Deleting your account in Settings permanently removes your account, your conversations and everything Recall indexed. Your Gmail itself is not changed.',
      ],
    },
    {
      title: 'Contact',
      paragraphs: [`Questions about this policy? Use the contact form on ${SITE}.`],
    },
  ],
}

const privacyFr: LegalDocument = {
  title: 'Politique de confidentialité',
  updated: 'Dernière mise à jour : 1er décembre 2026',
  intro: `Cette politique explique ce que Recall (${SITE}) collecte quand vous connectez votre boîte mail, comment ces données sont utilisées et comment les supprimer.`,
  sections: [
    {
      title: 'Ce que nous collectons',
      paragraphs: [
        'Votre profil Google : nom, adresse e-mail et photo de profil, pour créer votre compte.',
        'Dans les boîtes que vous connectez, en lecture seule : objets, expéditeurs, dates et contenu des messages, le texte des pièces jointes et les liens contenus dans vos e-mails.',
        'Vos questions à Recall et ses réponses, pour que vous retrouviez votre historique.',
      ],
    },
    {
      title: 'Comment nous les utilisons',
      paragraphs: [
        'Uniquement pour répondre à vos questions et montrer d’où vient chaque réponse. Pour rendre vos e-mails consultables, Recall transforme le texte en représentations numériques (embeddings) stockées avec votre compte.',
        'Nous ne vendons pas vos données, ne les utilisons pas pour la publicité et n’utilisons pas vos e-mails pour entraîner des modèles d’IA.',
      ],
    },
    {
      title: 'Services qui traitent vos données',
      paragraphs: [
        'Pour lire votre boîte, nous utilisons l’API Gmail avec une autorisation en lecture seule. Recall ne peut ni envoyer, ni supprimer, ni déplacer vos e-mails.',
        'Pour créer les embeddings et rédiger les réponses, le texte utile est envoyé à Google Gemini et, si activé, à OpenRouter. Ils le traitent pour renvoyer un résultat à Recall.',
      ],
    },
    {
      title: 'Données utilisateur Google',
      paragraphs: [
        'L’utilisation et le transfert par Recall des informations reçues des API Google respectent la Google API Services User Data Policy, y compris les exigences de Limited Use.',
      ],
    },
    {
      title: 'Stockage et sécurité',
      paragraphs: [
        'Vos données sont stockées dans notre base de données sur notre propre serveur et ne sont accessibles qu’au service Recall. Les connexions utilisent HTTPS et les sessions des cookies sécurisés, inaccessibles au JavaScript.',
      ],
    },
    {
      title: 'Vos choix',
      paragraphs: [
        'Vous pouvez à tout moment mettre en pause ou déconnecter une boîte depuis Recall, et retirer l’accès depuis les paramètres de votre compte Google.',
        'Supprimer votre compte dans les Paramètres efface définitivement votre compte, vos discussions et tout ce que Recall a indexé. Votre Gmail n’est pas modifié.',
      ],
    },
    {
      title: 'Contact',
      paragraphs: [`Une question sur cette politique ? Utilisez le formulaire de contact sur ${SITE}.`],
    },
  ],
}

const termsEn: LegalDocument = {
  title: 'Terms of use',
  updated: 'Last updated 1 December 2026',
  intro: `These terms apply when you use Recall at ${SITE}. By signing in, you accept them.`,
  sections: [
    {
      title: 'The service',
      paragraphs: [
        'Recall lets you ask questions about the email in inboxes you connect and shows the messages, files and links each answer is based on.',
        'Answers are generated by AI and can be wrong or incomplete. Check the cited sources before relying on an answer for anything important.',
      ],
    },
    {
      title: 'Your account',
      paragraphs: [
        'You sign in with a Google account and may only connect inboxes you are allowed to access. You are responsible for activity under your account.',
      ],
    },
    {
      title: 'Plans and limits',
      paragraphs: [
        'The free plan includes a daily number of questions and a storage limit shown in Settings. Limits and plans may change; we will show current limits in the app.',
      ],
    },
    {
      title: 'Acceptable use',
      paragraphs: [
        'Do not use Recall to break the law, to access data you are not entitled to, or to disrupt or overload the service.',
      ],
    },
    {
      title: 'Availability',
      paragraphs: [
        'Recall is provided as is, without guarantees of uninterrupted availability. We may change or discontinue features.',
      ],
    },
    {
      title: 'Ending your use',
      paragraphs: [
        'You can stop using Recall and delete your account at any time from Settings. We may suspend accounts that break these terms.',
      ],
    },
    {
      title: 'Changes and contact',
      paragraphs: [
        `We may update these terms and will change the date above when we do. Questions? Use the contact form on ${SITE}.`,
      ],
    },
  ],
}

const termsFr: LegalDocument = {
  title: 'Conditions d’utilisation',
  updated: 'Dernière mise à jour : 1er décembre 2026',
  intro: `Ces conditions s’appliquent quand vous utilisez Recall sur ${SITE}. En vous connectant, vous les acceptez.`,
  sections: [
    {
      title: 'Le service',
      paragraphs: [
        'Recall vous permet de poser des questions sur les e-mails des boîtes que vous connectez et montre les messages, fichiers et liens sur lesquels repose chaque réponse.',
        'Les réponses sont générées par une IA et peuvent être fausses ou incomplètes. Vérifiez les sources citées avant de vous fier à une réponse pour une décision importante.',
      ],
    },
    {
      title: 'Votre compte',
      paragraphs: [
        'Vous vous connectez avec un compte Google et ne pouvez connecter que des boîtes auxquelles vous avez le droit d’accéder. Vous êtes responsable de l’activité de votre compte.',
      ],
    },
    {
      title: 'Offres et limites',
      paragraphs: [
        'L’offre gratuite comprend un nombre de questions par jour et une limite de stockage indiqués dans les Paramètres. Ces limites peuvent évoluer ; l’application affiche toujours les limites en vigueur.',
      ],
    },
    {
      title: 'Usage acceptable',
      paragraphs: [
        'N’utilisez pas Recall pour enfreindre la loi, accéder à des données auxquelles vous n’avez pas droit, ou perturber ou surcharger le service.',
      ],
    },
    {
      title: 'Disponibilité',
      paragraphs: [
        'Recall est fourni tel quel, sans garantie de disponibilité continue. Nous pouvons modifier ou arrêter des fonctionnalités.',
      ],
    },
    {
      title: 'Fin d’utilisation',
      paragraphs: [
        'Vous pouvez arrêter d’utiliser Recall et supprimer votre compte à tout moment depuis les Paramètres. Nous pouvons suspendre les comptes qui enfreignent ces conditions.',
      ],
    },
    {
      title: 'Modifications et contact',
      paragraphs: [
        `Nous pouvons mettre à jour ces conditions et modifierons alors la date ci-dessus. Une question ? Utilisez le formulaire de contact sur ${SITE}.`,
      ],
    },
  ],
}

export const LEGAL: Record<LegalKind, Record<Lang, LegalDocument>> = {
  privacy: { en: privacyEn, fr: privacyFr },
  terms: { en: termsEn, fr: termsFr },
}
