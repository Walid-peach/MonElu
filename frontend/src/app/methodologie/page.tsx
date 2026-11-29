import type { Metadata } from 'next'
import Link from 'next/link'
import { JsonLd } from '@/components/JsonLd'
import { LegalPageLayout, LegalSection } from '@/components/LegalPageLayout'
import { METHODOLOGIE_FAQ } from '@/lib/faq'
import { buildFaqJsonLd } from '@/lib/seo'
import { canonicalUrl } from '@/lib/site'

const REPO_BASE = 'https://github.com/Walid-peach/MonElu/blob/master'
const LINEAGE_DOCS = 'https://walid-peach.github.io/MonElu/dbt-docs/'

export const metadata: Metadata = {
  title: 'Méthodologie - MonÉlu',
  description:
    "Comment MonÉlu calcule chaque chiffre affiché : présence, alignement de parti, majorité, et limites connues.",
  alternates: {
    canonical: canonicalUrl('/methodologie'),
    // Markdown twin (MON-271) - the calculation definitions, which are the
    // thing an agent citing this site most needs and most often gets wrong.
    types: { 'text/markdown': canonicalUrl('/methodologie.md') },
  },
}

const textStyle = { fontSize: '15px', lineHeight: 1.75, color: 'var(--dp-text-secondary)', margin: 0 }
const linkStyle = { color: 'var(--dp-text)', fontWeight: 600 }
const sourceLineStyle = { fontSize: '13.5px', color: 'var(--dp-text-secondary)', margin: '10px 0 0' }

/**
 * Section heading for a question marked up in the page's `FAQPage` JSON-LD
 * (MON-268). Reading the title from the same array the markup is built from is
 * what makes "the question text is visible on the page" true by construction
 * rather than by review.
 */
function faqTitle(id: string): string {
  const item = METHODOLOGIE_FAQ.find(entry => entry.id === id)
  if (!item) throw new Error(`No FAQ entry for section "${id}"`)
  return item.question
}

export default function MethodologiePage() {
  return (
    <LegalPageLayout eyebrow="Vérifiabilité" title="Méthodologie">
      <JsonLd data={buildFaqJsonLd(METHODOLOGIE_FAQ)} />
      <LegalSection id="intro" title="Pourquoi cette page">
        <p style={textStyle}>
          Un chiffre affiché sans méthode n&apos;est qu&apos;une affirmation. Cette page décrit, en français
          courant, comment chaque statistique de MonÉlu est calculée : la formule exacte, le code source qui
          l&apos;implémente, et ses limites connues. Aucun calcul n&apos;est fait &laquo;&nbsp;à la main&nbsp;&raquo;
          ni ajusté au cas par cas - tout part des données publiques de l&apos;Assemblée nationale et suit une
          règle unique, appliquée de la même façon à chaque député et chaque groupe.
        </p>
      </LegalSection>

      <LegalSection id="presence" title={faqTitle('presence')}>
        <p style={{ ...textStyle, marginBottom: '10px' }}>
          Le taux de présence d&apos;un député compte <strong>toute position enregistrée</strong> lors d&apos;un
          scrutin : pour, contre, abstention, <strong>et non-votant</strong>. Un député &laquo;&nbsp;non-votant&nbsp;&raquo;
          était présent dans l&apos;hémicycle sans exprimer de vote - c&apos;est une particularité documentée des
          données de l&apos;Assemblée, pas une absence.
        </p>
        <p style={{ ...textStyle, marginBottom: '10px' }}>
          Le dénominateur n&apos;est pas &laquo;&nbsp;tous les scrutins depuis juillet 2024&nbsp;&raquo; mais
          uniquement les scrutins tenus <strong>pendant que le député siège</strong> : sur chacun de ses mandats
          de la législature, à partir du jour où il a pris ses fonctions. Un député élu en cours de législature
          n&apos;est donc pas pénalisé pour des votes antérieurs à son entrée en fonction, ni un député parti au
          gouvernement puis revenu pour les votes de son suppléant.
        </p>
        <p style={textStyle}>
          Ce calcul unique est la <strong>seule</strong> définition de la présence utilisée sur MonÉlu - l&apos;API,
          l&apos;assistant de recherche et les fiches députés s&apos;y conforment tous. C&apos;est pourquoi Yaël
          Braun-Pivet, Présidente de l&apos;Assemblée nationale, affiche 100&nbsp;% de présence : elle est recensée
          sur chaque scrutin par construction des données de l&apos;AN.
        </p>
        <p style={sourceLineStyle}>
          Source :{' '}
          <a href={`${REPO_BASE}/transform/models/marts/mart_deputy_scorecard.sql`} target="_blank" rel="noopener noreferrer" style={linkStyle}>
            mart_deputy_scorecard.sql
          </a>{' '}
          ·{' '}
          <a href={`${REPO_BASE}/docs/decisions.md`} target="_blank" rel="noopener noreferrer" style={linkStyle}>
            ADR-019, décision architecturale
          </a>
        </p>
      </LegalSection>

      <LegalSection id="deputes-suivis" title={faqTitle('deputes-suivis')}>
        <p style={textStyle}>
          L&apos;Assemblée nationale compte 577 sièges. Le compteur &laquo;&nbsp;députés suivis&nbsp;&raquo;
          affiché sur MonÉlu dénombre l&apos;ensemble des député·e·s ayant siégé au moins une fois depuis le
          début de la XVIIᵉ législature (7 juillet 2024) - y compris celles et ceux remplacé·e·s en cours de
          mandat (décès, nomination au gouvernement, invalidation d&apos;élection). Ce total est donc
          naturellement supérieur à 577.
        </p>
      </LegalSection>

      <LegalSection id="alignement" title={faqTitle('alignement')}>
        <p style={{ ...textStyle, marginBottom: '10px' }}>
          Pour chaque scrutin, MonÉlu calcule la <strong>position majoritaire</strong> du groupe parlementaire du
          député (pour, contre ou abstention - les non-votants ne comptent pas dans ce calcul). Un vote du député
          est dit &laquo;&nbsp;dissident&nbsp;&raquo; lorsque sa position diffère de celle-ci.
        </p>
        <p style={{ ...textStyle, marginBottom: '10px' }}>
          <strong>Limite connue :</strong> l&apos;historique complet du député est comparé à son groupe
          parlementaire <strong>actuel</strong>, même s&apos;il en a changé en cours de mandat. Un député ayant
          changé de groupe verra donc ses votes antérieurs au changement évalués par rapport à son nouveau groupe,
          pas celui auquel il appartenait au moment du vote.
        </p>
        <p style={textStyle}>
          En cas d&apos;égalité stricte entre deux positions au sein d&apos;un groupe (par exemple 40 pour /
          40 contre), le départage suit une règle déterministe et documentée dans le code plutôt qu&apos;un
          résultat arbitraire dépendant de l&apos;ordre de retour de la base de données.
        </p>
        <p style={sourceLineStyle}>
          Source :{' '}
          <a href={`${REPO_BASE}/transform/models/marts/mart_party_alignment.sql`} target="_blank" rel="noopener noreferrer" style={linkStyle}>
            mart_party_alignment.sql
          </a>{' '}
          ·{' '}
          <a href={`${REPO_BASE}/transform/models/intermediate/int_party_vote_majority.sql`} target="_blank" rel="noopener noreferrer" style={linkStyle}>
            int_party_vote_majority.sql
          </a>
        </p>
      </LegalSection>

      <LegalSection id="quiz" title={faqTitle('quiz')}>
        <p style={{ ...textStyle, marginBottom: '10px' }}>
          Le quiz compare vos réponses aux positions <strong>réellement enregistrées</strong> de chaque
          député sur les mêmes scrutins. Votre pourcentage d&apos;accord avec un député est simplement&nbsp;:
          nombre de scrutins où vous avez voté pareil, divisé par le nombre de scrutins comparables.
          Seules les positions <strong>exprimées</strong> comptent (pour, contre, abstention)&nbsp;: un député
          non-votant ou absent sur un scrutin n&apos;est ni d&apos;accord ni en désaccord avec vous - ce
          scrutin est simplement retiré du dénominateur pour ce député.
        </p>
        <p style={{ ...textStyle, marginBottom: '10px' }}>
          <strong>Seuil de comparabilité&nbsp;:</strong> un député (ou un groupe) n&apos;apparaît dans le
          classement que s&apos;il a une position exprimée sur au moins la moitié de vos réponses, avec un
          minimum de deux scrutins - un seul scrutin partagé ne fait pas un profil politique. Même règle
          pour le &laquo;&nbsp;député le plus éloigné&nbsp;&raquo;&nbsp;: un 0&nbsp;% calculé sur deux votes
          ne peut pas faire la une du résultat.
        </p>
        <p style={{ ...textStyle, marginBottom: '10px' }}>
          L&apos;accord avec un <strong>groupe parlementaire</strong> se calcule contre sa ligne majoritaire,
          scrutin par scrutin&nbsp;: la position exprimée la plus fréquente parmi ses membres. Si deux
          positions sont à égalité stricte au sein du groupe, le groupe n&apos;a pas de ligne sur ce scrutin
          et il est ignoré pour ce calcul.
        </p>
        <p style={{ ...textStyle, marginBottom: '10px' }}>
          <strong>Le questionnaire</strong> est un ensemble d&apos;une dizaine de scrutins réels, choisi selon
          trois critères&nbsp;: des votes sur l&apos;ensemble d&apos;un texte (pas des amendements), une forte
          participation (au moins 400 votants sur 577), et un vrai clivage (le camp minoritaire pèse au moins
          35&nbsp;% des pour+contre exprimés). La sélection est versionnée (par exemple
          &laquo;&nbsp;2026-Q3&nbsp;&raquo;), revue trimestriellement, et chaque résultat partagé garde la
          version du questionnaire qui l&apos;a produit. La formulation des questions reste descriptive du
          texte voté, jamais orientée.
        </p>
        <p style={textStyle}>
          <strong>Vie privée&nbsp;:</strong> le calcul se fait côté serveur mais rien n&apos;est
          enregistré - ni vos réponses, ni votre code postal. Seul un résultat que vous choisissez
          explicitement de partager est stocké, et il est alors <strong>recalculé par le serveur</strong> à
          partir de vos réponses&nbsp;: une carte de résultat MonÉlu ne peut pas contenir de pourcentages
          fabriqués.
        </p>
        <p style={sourceLineStyle}>
          Source :{' '}
          <a href={`${REPO_BASE}/api/routers/quiz.py`} target="_blank" rel="noopener noreferrer" style={linkStyle}>
            quiz.py
          </a>{' '}
          ·{' '}
          <a href={`${REPO_BASE}/api/quiz_data.py`} target="_blank" rel="noopener noreferrer" style={linkStyle}>
            quiz_data.py (questionnaire versionné)
          </a>{' '}
          ·{' '}
          <a href={`${REPO_BASE}/docs/decisions.md`} target="_blank" rel="noopener noreferrer" style={linkStyle}>
            ADR-025, décision architecturale
          </a>
        </p>
      </LegalSection>

      <LegalSection id="adopte-rejete" title={faqTitle('adopte-rejete')}>
        <p style={textStyle}>
          Le résultat d&apos;un scrutin (adopté ou rejeté) n&apos;est jamais recalculé par MonÉlu : il est repris
          tel quel du champ officiel publié par l&apos;Assemblée nationale pour ce scrutin. La 17ᵉ législature
          n&apos;ayant pas de majorité stable, les scrutins rejetés sont, à ce jour, plus nombreux que les scrutins
          adoptés.
        </p>
        <p style={sourceLineStyle}>
          Source :{' '}
          <a href={`${REPO_BASE}/transform/models/staging/stg_votes.sql`} target="_blank" rel="noopener noreferrer" style={linkStyle}>
            stg_votes.sql
          </a>
        </p>
      </LegalSection>

      <LegalSection id="participation" title={faqTitle('participation')}>
        <p style={textStyle}>
          La participation à un scrutin est la part des 577 sièges de l&apos;Assemblée occupés par un député ayant une position enregistrée sur ce scrutin, non-votants compris, selon la même règle que le taux de présence. Elle compte des votes, pas des présences : un député peut être dans l&apos;hémicycle sans voter, ou voter par délégation sans y être (chacun en porte une au plus). Elle est comparée à la médiane des scrutins du même type, parce qu&apos;un scrutin ordinaire réunit d&apos;habitude une petite partie de l&apos;hémicycle et un vote solennel presque tous les députés. La majorité requise est la moitié des suffrages exprimés (pour et contre) plus une, sauf pour une motion de censure, qui doit réunir la majorité des 577 députés, soit 289 voix.
        </p>
        <p style={sourceLineStyle}>
          Source :{' '}
          <a href={`${REPO_BASE}/api/routers/votes.py`} target="_blank" rel="noopener noreferrer" style={linkStyle}>
            votes.py
          </a>
        </p>
      </LegalSection>

      <LegalSection id="lois" title="Les pages des textes de loi">
        <p style={{ ...textStyle, marginBottom: '10px' }}>
          Chaque texte qui a fait l&apos;objet d&apos;au moins un scrutin public a sa page sur{' '}
          <Link href="/lois" style={{ color: 'var(--dp-text)', textDecoration: 'underline' }}>/lois</Link>. Son parcours, du dépôt à la promulgation, vient de l&apos;export{' '}
          <em>Dossiers législatifs</em> de l&apos;Assemblée nationale et il est complet : chaque lecture, chaque
          commission et chaque décision y figurent, y compris au Sénat.
        </p>
        <p style={textStyle}>
          Les votes, en revanche, ne sont reliés à leur texte que depuis le <strong>26 mars 2026</strong> :
          l&apos;Assemblée ne publiait pas ce lien avant cette date. Pour un texte plus ancien, les premières
          étapes du parcours s&apos;affichent sans vote, ce qui ne veut pas dire qu&apos;aucun vote n&apos;a eu lieu.
          Le statut affiché (« Promulguée », « En navette parlementaire »…) est déduit de la dernière décision
          officielle, citée telle quelle sur chaque page.
        </p>
      </LegalSection>

      <LegalSection id="horizon" title={faqTitle('horizon')}>
        <p style={{ ...textStyle, marginBottom: '10px' }}>
          La base de production couvre les scrutins depuis le <strong>1er juillet 2025</strong> (limite de
          l&apos;offre gratuite de la base de données hébergée ; l&apos;historique complet depuis le début de la
          législature, le 7 juillet 2024, est disponible en environnement de développement).
        </p>
        <p style={textStyle}>
          Les données sont actualisées <strong>automatiquement chaque jour ouvré à 6h UTC</strong> : ingestion des
          nouveaux scrutins et fiches de députés, reconstruction de l&apos;index de recherche sémantique, puis
          recalcul des statistiques agrégées (présence, alignement, scorecards).
        </p>
      </LegalSection>

      <LegalSection id="limites" title={faqTitle('limites')}>
        <ul style={{ fontSize: '15px', lineHeight: 1.85, color: 'var(--dp-text-secondary)', margin: 0, paddingLeft: '20px' }}>
          <li>
            <strong>Non-votant ≠ abstention</strong> : un non-votant était présent sans exprimer d&apos;opinion ;
            une abstention est une position exprimée. Les pourcentages pour/contre/abstention affichés se
            calculent uniquement sur les positions exprimées (non-votant exclu de ce calcul-là, mais inclus dans
            la présence).
          </li>
          <li>
            <strong>Parti actuel, pas parti historique</strong> : voir la limite décrite ci-dessus pour
            l&apos;alignement de parti.
          </li>
          <li>
            <strong>2 députés sur 577</strong> n&apos;ont pas de groupe parlementaire actif identifié dans les
            données source - cas limite documenté, non un bug d&apos;ingestion.
          </li>
          <li>
            <strong>Les réponses de l&apos;assistant de recherche</strong> (IA) sont une aide à la lecture, pas
            une source officielle - la donnée brute et son scrutin d&apos;origine font toujours foi. Voir la{' '}
            <a href="/licence-donnees" style={linkStyle}>licence des données</a>.
          </li>
        </ul>
      </LegalSection>

      <LegalSection id="resumes" title="Comment sont écrits les résumés">
        <p style={{ fontSize: '15px', lineHeight: 1.85, color: 'var(--dp-text-secondary)', margin: 0 }}>
          Le titre officiel de chaque scrutin vient de l&apos;Assemblée nationale. Le résumé affiché en dessous est
          écrit par un modèle d&apos;IA à partir du texte officiel voté : l&apos;amendement, l&apos;article ou les
          articles du texte tels qu&apos;ils ont été examinés. Il peut contenir des erreurs, et il décrit le texte
          examiné : une modification faite en séance n&apos;y figure pas. Sans texte officiel disponible, aucun résumé
          n&apos;est écrit et seul le titre s&apos;affiche. Une motion reçoit une phrase type, écrite sans IA selon son
          type et son résultat. Les lignes de l&apos;agenda sont reformulées par IA à partir de l&apos;ordre du jour.
          Seuls le scrutin officiel et les positions enregistrées font foi.
        </p>
      </LegalSection>

      <LegalSection id="code" title={faqTitle('code')}>
        <p style={{ ...textStyle, marginBottom: '10px' }}>
          L&apos;intégralité du code de transformation des données (ingestion, agrégation, API) est publique. Le
          schéma de dépendances entre les modèles de données (lineage) est généré automatiquement à chaque
          modification :
        </p>
        <p style={textStyle}>
          <a href={LINEAGE_DOCS} target="_blank" rel="noopener noreferrer" style={linkStyle}>
            Documentation et lineage dbt
          </a>{' '}
          ·{' '}
          <a href="https://github.com/Walid-peach/MonElu" target="_blank" rel="noopener noreferrer" style={linkStyle}>
            Code source sur GitHub
          </a>
        </p>
      </LegalSection>

      <LegalSection id="contact" title="Une erreur ou une incohérence à signaler ?">
        <p style={textStyle}>
          Chaque fiche de député et de scrutin porte un bouton « Signaler une erreur » qui joint la page
          concernée au message ; la page <Link href="/contact" style={{ color: 'var(--dp-text)' }}>contact</Link>{' '}
          détaille les autres canaux. Toute correction de méthode fait l&apos;objet d&apos;une mise à jour de
          cette page.
        </p>
      </LegalSection>
    </LegalPageLayout>
  )
}
