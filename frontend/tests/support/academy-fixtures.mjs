const DEFAULT_PROGRESS = () => ({
  status: "not_started",
  completion_percent: 0,
  last_position_seconds: null,
  last_page: null,
  started_at: null,
  completed_at: null,
});

function lessonResource(resource) {
  return {
    is_validation_resource: false,
    ...resource,
  };
}

function lessonProgress(overrides = {}) {
  return {
    ...DEFAULT_PROGRESS(),
    ...overrides,
  };
}

function courseProgress(overrides = {}) {
  return {
    course_id: null,
    status: "not_started",
    completion_percent: 0,
    started_at: null,
    completed_at: null,
    last_lesson_id: null,
    ...overrides,
  };
}

const ACADEMY_TRACKS = [
  {
    id: "track-debutant",
    slug: "debutant",
    title: "Parcours Debutant",
    description: "Construire des bases solides avant le premier investissement sur la BRVM.",
    level: "Debutant",
    callout: "Comprendre le marche, ouvrir son compte et executer ses premiers ordres avec methode.",
    order_index: 1,
    courses: [
      {
        id: "course-debutant-fondations",
        slug: "fondations-brvm",
        title: "Fondations BRVM",
        description: "Le vocabulaire, les acteurs du marche, le risque et les reflexes de base.",
        overview: "Ce cours pose les bases de l'investissement BRVM: ecosysteme, acteurs, cotation, risque, liquidite et lecture simple d'une action.",
        cover_image_url: "/academy/covers/lecon-01-ecosysteme-brvm.png",
        estimated_duration_minutes: 170,
        order_index: 1,
        lessons: [
          {
            id: "lesson-debutant-01",
            slug: "ecosysteme-brvm",
            title: "L'ecosysteme BRVM",
            summary: "Comprendre le role de la BRVM, du DC/BR et des SGI.",
            estimated_duration_minutes: 25,
            order_index: 1,
            content_markdown: "## Objectif\nIdentifier les acteurs qui rendent possible un investissement a la BRVM.",
            resources: [
              lessonResource({
                id: "resource-debutant-01-1",
                resource_type: "video",
                title: "Video d'introduction a la BRVM",
                description: "Presentation rapide des acteurs du marche.",
                url: "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                mime_type: "video/mp4",
                duration_seconds: 420,
                order_index: 1,
                is_downloadable: false,
              }),
              lessonResource({
                id: "resource-debutant-01-2",
                resource_type: "file",
                title: "Fiche memoire BRVM",
                description: "Resume imprimable des acteurs et du circuit d'un ordre.",
                url: "/app/academie/supports/fiche-memoire-brvm",
                mime_type: "text/html",
                order_index: 2,
                is_downloadable: false,
              }),
            ],
          },
          {
            id: "lesson-debutant-02",
            slug: "lire-une-cotation",
            title: "Lire une cotation",
            summary: "Decoder cours, variation, volume et rendement.",
            estimated_duration_minutes: 30,
            order_index: 2,
            content_markdown: "## Objectif\nSavoir lire une ligne de cotation sans confusion.",
            resources: [
              lessonResource({
                id: "resource-debutant-02-1",
                resource_type: "link",
                title: "Page de cotation BRVM",
                description: "Source externe pour observer une cotation en direct ou differee.",
                url: "https://www.brvm.org/",
                order_index: 1,
                is_downloadable: false,
              }),
            ],
          },
          {
            id: "lesson-debutant-03",
            slug: "objectif-horizon-budget",
            title: "Objectif, horizon et budget",
            summary: "Definir pourquoi on investit et combien on peut immobiliser.",
            estimated_duration_minutes: 25,
            order_index: 3,
            content_markdown: "## Objectif\nClarifier le but avant de chercher la bonne action.",
            resources: [
              lessonResource({
                id: "resource-debutant-03-1",
                resource_type: "file",
                title: "Grille objectif et horizon",
                description: "Support pour cadrer son projet avant le premier achat.",
                url: "/app/academie/supports/grille-objectif-et-horizon",
                mime_type: "text/html",
                order_index: 1,
                is_downloadable: false,
              }),
            ],
          },
          {
            id: "lesson-debutant-04",
            slug: "risque-et-volatilite",
            title: "Risque et volatilite",
            summary: "Distinguer mouvement de prix et vrai risque d'entreprise.",
            estimated_duration_minutes: 25,
            order_index: 4,
            content_markdown: "## Objectif\nNe pas confondre un titre qui bouge avec un titre qui est mauvais.",
            resources: [
              lessonResource({
                id: "resource-debutant-04-1",
                resource_type: "file",
                title: "Fiche risque et volatilite",
                description: "Repere simple pour distinguer bruit de marche et vrai risque.",
                url: "/app/academie/supports/fiche-risque-et-volatilite",
                mime_type: "text/html",
                order_index: 1,
                is_downloadable: false,
              }),
            ],
          },
          {
            id: "lesson-debutant-05",
            slug: "liquidite-et-volume",
            title: "Liquidite et volume",
            summary: "Lire la facilite d'achat et de vente d'un titre.",
            estimated_duration_minutes: 25,
            order_index: 5,
            content_markdown: "## Objectif\nEviter d'entrer sur un titre qu'on ne pourra pas sortir proprement.",
            resources: [
              lessonResource({
                id: "resource-debutant-05-1",
                resource_type: "link",
                title: "Observer le volume BRVM",
                description: "Point d'entree pour suivre la liquidite d'une valeur.",
                url: "https://www.brvm.org/",
                order_index: 1,
                is_downloadable: false,
              }),
              lessonResource({
                id: "resource-debutant-05-2",
                resource_type: "file",
                title: "Quiz final debutant",
                description: "Validation des reflexes de base avant de passer au niveau suivant.",
                url: "/app/academie/supports/quiz-final-debutant",
                mime_type: "text/html",
                order_index: 2,
                is_downloadable: false,
                is_validation_resource: true,
              }),
              lessonResource({
                id: "resource-debutant-05-3",
                resource_type: "file",
                title: "Simulation du premier achat complet",
                description: "Capstone de fin de niveau pour preparer un premier ordre de bout en bout.",
                url: "/app/academie/supports/simulation-du-premier-achat-complet",
                mime_type: "text/html",
                order_index: 3,
                is_downloadable: false,
                is_validation_resource: true,
              }),
            ],
          },
        ],
      },
    ],
  },
  {
    id: "track-intermediaire",
    slug: "intermediaire",
    title: "Parcours Intermediaire",
    description: "Lire les chiffres, comparer les entreprises et construire une these claire.",
    level: "Intermediaire",
    callout: "Passer d'un investisseur curieux a un investisseur structure.",
    order_index: 2,
    courses: [
      {
        id: "course-intermediaire-lecture-financiere",
        slug: "lecture-financiere",
        title: "Lecture financiere BRVM",
        description: "Lire bilan, resultat, dividende et gouvernance sans noyer l'essentiel.",
        overview: "Ce cours se concentre sur la lecture operationnelle d'un rapport annuel BRVM, des ratios de base, de la gouvernance et des signaux de qualite.",
        cover_image_url: "/academy/covers/lecon-15-lire-rapport-annuel.png",
        estimated_duration_minutes: 270,
        order_index: 1,
        lessons: [
          {
            id: "lesson-intermediaire-01",
            slug: "lire-un-bilan",
            title: "Lire un bilan",
            summary: "Identifier actifs, dette, liquidite et structure financiere.",
            estimated_duration_minutes: 35,
            order_index: 1,
            content_markdown: "## Ce qu'il faut chercher\n- La qualite des actifs.\n- Le poids de la dette.\n- La tresorerie disponible.",
            resources: [
              lessonResource({
                id: "resource-intermediaire-01-1",
                resource_type: "file",
                title: "Grille de lecture du bilan",
                description: "Support de revision avec les postes a verifier.",
                url: "/app/academie/supports/grille-de-lecture-du-bilan",
                mime_type: "text/html",
                order_index: 1,
                is_downloadable: false,
              }),
            ],
          },
          {
            id: "lesson-intermediaire-02",
            slug: "compte-resultat-cashflow",
            title: "Compte de resultat et cash-flow",
            summary: "Relier croissance, marge et generation de cash.",
            estimated_duration_minutes: 40,
            order_index: 2,
            content_markdown: "## Objectif\nNe pas confondre resultat comptable et veritable creation de cash.",
            resources: [
              lessonResource({
                id: "resource-intermediaire-02-1",
                resource_type: "link",
                title: "Glossaire ratios financiers",
                description: "Raccourci de revision des definitions utiles.",
                url: "/app/academie/supports/glossaire-ratios-financiers",
                order_index: 1,
                is_downloadable: false,
              }),
            ],
          },
        ],
      },
    ],
  },
  {
    id: "track-expert",
    slug: "expert",
    title: "Parcours Expert",
    description: "Affiner la valorisation, la gestion du risque et la discipline d'un portefeuille exigeant.",
    level: "Expert",
    callout: "Transformer une bonne analyse en process d'investissement durable.",
    order_index: 3,
    courses: [
      {
        id: "course-expert-valorisation-avancee",
        slug: "valorisation-avancee",
        title: "Valorisation avancee",
        description: "DCF, comparables et analyse qualitative avances pour les dossiers BRVM.",
        overview: "Ce cours relie les techniques de valorisation aux limites pratiques du marche regional et a la qualite des donnees disponibles.",
        cover_image_url: "/academy/covers/lecon-23-dcf-pragmatique.png",
        estimated_duration_minutes: 245,
        order_index: 1,
        lessons: [
          {
            id: "lesson-expert-01",
            slug: "dcf-pragmatique",
            title: "DCF pragmatique",
            summary: "Utiliser le DCF comme cadre de reflexion, pas comme machine a precision trompeuse.",
            estimated_duration_minutes: 45,
            order_index: 1,
            content_markdown: "## Point de vigilance\nUn DCF ne compense pas des hypotheses faibles.",
            resources: [
              lessonResource({
                id: "resource-expert-01-1",
                resource_type: "file",
                title: "Modele DCF simplifie",
                description: "Support pour construire un encadrement de valeur raisonnable.",
                url: "/app/academie/supports/modele-dcf-simplifie",
                mime_type: "text/html",
                order_index: 1,
                is_downloadable: false,
              }),
            ],
          },
          {
            id: "lesson-expert-02",
            slug: "comparables-et-moat",
            title: "Comparables et moat",
            summary: "Combiner multiples boursiers et qualite du business model.",
            estimated_duration_minutes: 35,
            order_index: 2,
            content_markdown: "## Comparables utiles\nUn multiple n'a de sens que compare a des entreprises proches en qualite, croissance et risque.",
            resources: [
              lessonResource({
                id: "resource-expert-02-1",
                resource_type: "link",
                title: "Checklist moat et management",
                description: "Questions de revue qualitative avant investissement.",
                url: "/app/academie/supports/checklist-moat-et-management",
                order_index: 1,
                is_downloadable: false,
              }),
            ],
          },
        ],
      },
    ],
  },
];

function buildIndex() {
  const tracksBySlug = new Map();
  const coursesBySlug = new Map();
  const coursesById = new Map();
  const lessonsByKey = new Map();
  const lessonsById = new Map();

  for (const track of ACADEMY_TRACKS) {
    tracksBySlug.set(track.slug, track);
    for (const course of track.courses) {
      coursesBySlug.set(course.slug, course);
      coursesById.set(course.id, course);
      for (const lesson of course.lessons) {
        const lessonRecord = { ...lesson, course_id: course.id, course_slug: course.slug, track_id: track.id, track_slug: track.slug };
        lessonsByKey.set(`${course.slug}:${lesson.slug}`, lessonRecord);
        lessonsById.set(lesson.id, lessonRecord);
      }
    }
  }

  return { tracksBySlug, coursesBySlug, coursesById, lessonsByKey, lessonsById };
}

function cloneProgress(value) {
  return {
    ...value,
    started_at: value.started_at,
    completed_at: value.completed_at,
  };
}

function createInitialState() {
  const index = buildIndex();
  const lessonProgressById = new Map();
  const courseProgressById = new Map();

  for (const lesson of index.lessonsById.values()) {
    lessonProgressById.set(lesson.id, lessonProgress());
  }
  for (const course of index.coursesById.values()) {
    courseProgressById.set(course.id, courseProgress({ course_id: course.id }));
  }

  return {
    index,
    lessonProgressById,
    courseProgressById,
  };
}

function createAcademyStore() {
  const state = createInitialState();

  function reset() {
    const next = createInitialState();
    state.index = next.index;
    state.lessonProgressById = next.lessonProgressById;
    state.courseProgressById = next.courseProgressById;
  }

  function getLessonProgress(lessonId) {
    return cloneProgress(state.lessonProgressById.get(lessonId) || lessonProgress());
  }

  function getCourseProgress(courseId) {
    return cloneProgress(state.courseProgressById.get(courseId) || courseProgress({ course_id: courseId }));
  }

  function isLessonStarted(progress) {
    return progress.status !== "not_started" || progress.completion_percent > 0;
  }

  function isLessonComplete(progress) {
    return progress.status === "completed" || progress.completion_percent >= 100;
  }

  function pickNextLessonSlug(course) {
    for (const lesson of course.lessons) {
      if (!isLessonComplete(getLessonProgress(lesson.id))) {
        return lesson.slug;
      }
    }
    return null;
  }

  function buildResource(resource) {
    return {
      id: resource.id,
      lesson_id: resource.lesson_id,
      resource_type: resource.resource_type,
      title: resource.title,
      description: resource.description || null,
      url: resource.url,
      mime_type: resource.mime_type || null,
      duration_seconds: resource.duration_seconds ?? null,
      order_index: resource.order_index,
      is_downloadable: Boolean(resource.is_downloadable),
      is_validation_resource: Boolean(resource.is_validation_resource),
    };
  }

  function buildLessonSummary(lesson) {
    const progress = getLessonProgress(lesson.id);
    return {
      id: lesson.id,
      slug: lesson.slug,
      title: lesson.title,
      summary: lesson.summary,
      estimated_duration_minutes: lesson.estimated_duration_minutes,
      order_index: lesson.order_index,
      resource_count: lesson.resources.length,
      resources: lesson.resources.map(buildResource),
      progress,
    };
  }

  function buildCourseCard(course, track) {
    const progress = getCourseProgress(course.id);
    const completedLessonCount = course.lessons.filter((lesson) => isLessonComplete(getLessonProgress(lesson.id))).length;
    return {
      id: course.id,
      track_id: track.id,
      track_slug: track.slug,
      track_title: track.title,
      slug: course.slug,
      title: course.title,
      description: course.description,
      overview: course.overview,
      cover_image_url: course.cover_image_url,
      estimated_duration_minutes: course.estimated_duration_minutes,
      order_index: course.order_index,
      lesson_count: course.lessons.length,
      completed_lesson_count: completedLessonCount,
      validation_resource_count: course.lessons.reduce((count, lesson) => count + lesson.resources.filter((resource) => resource.is_validation_resource).length, 0),
      progress_percent: progress.completion_percent,
      status: progress.status,
      next_lesson_slug: pickNextLessonSlug(course),
    };
  }

  function buildTrackResponse(track) {
    const courses = track.courses.map((course) => buildCourseCard(course, track));
    return {
      id: track.id,
      slug: track.slug,
      title: track.title,
      description: track.description,
      level: track.level,
      callout: track.callout,
      order_index: track.order_index,
      course_count: courses.length,
      total_duration_minutes: courses.reduce((total, course) => total + course.estimated_duration_minutes, 0),
      courses,
    };
  }

  function buildTracksResponse(userKey) {
    return {
      user_key: userKey,
      tracks: ACADEMY_TRACKS.map((track) => buildTrackResponse(track)),
    };
  }

  function buildDashboardResponse(userKey) {
    const tracks = ACADEMY_TRACKS.map((track) => buildTrackResponse(track));
    const allCourses = tracks.flatMap((track) => track.courses);
    const allLessons = ACADEMY_TRACKS.flatMap((track) => track.courses.flatMap((course) => course.lessons));
    const coursesStarted = allCourses.filter((course) => course.status !== "not_started").length;
    const coursesCompleted = allCourses.filter((course) => course.status === "completed").length;
    const lessonsCompleted = allLessons.filter((lesson) => isLessonComplete(getLessonProgress(lesson.id))).length;
    const globalProgress = allCourses.length
      ? Math.round((allCourses.reduce((total, course) => total + course.progress_percent, 0) / allCourses.length) * 100) / 100
      : 0;

    let continueLearning = null;
    for (const track of tracks) {
      for (const course of track.courses) {
        if (course.status === "in_progress" && course.next_lesson_slug) {
          const lesson = ACADEMY_TRACKS
            .find((item) => item.slug === track.slug)
            ?.courses.find((item) => item.slug === course.slug)
            ?.lessons.find((item) => item.slug === course.next_lesson_slug);
          if (lesson) {
            continueLearning = {
              course_slug: course.slug,
              course_title: course.title,
              lesson_slug: lesson.slug,
              lesson_title: lesson.title,
              track_title: track.title,
              progress_percent: course.progress_percent,
            };
            break;
          }
        }
      }
      if (continueLearning) break;
    }

    if (!continueLearning) {
      for (const track of tracks) {
        for (const course of track.courses) {
          if (course.next_lesson_slug) {
            const lesson = ACADEMY_TRACKS
              .find((item) => item.slug === track.slug)
              ?.courses.find((item) => item.slug === course.slug)
              ?.lessons.find((item) => item.slug === course.next_lesson_slug);
            if (lesson) {
              continueLearning = {
                course_slug: course.slug,
                course_title: course.title,
                lesson_slug: lesson.slug,
                lesson_title: lesson.title,
                track_title: track.title,
                progress_percent: course.progress_percent,
              };
              break;
            }
          }
        }
        if (continueLearning) break;
      }
    }

    return {
      user_key: userKey,
      summary: {
        courses_started: coursesStarted,
        courses_completed: coursesCompleted,
        lessons_completed: lessonsCompleted,
        global_progress_percent: globalProgress,
      },
      continue_learning: continueLearning,
      tracks,
    };
  }

  function buildCourseResponse(userKey, courseSlug) {
    const track = ACADEMY_TRACKS.find((item) => item.courses.some((course) => course.slug === courseSlug));
    if (!track) return null;
    const course = track.courses.find((item) => item.slug === courseSlug);
    if (!course) return null;
    const trackResponse = buildTrackResponse(track);
    const courseResponse = trackResponse.courses.find((item) => item.slug === courseSlug);
    const lessons = course.lessons.map((lesson) => buildLessonSummary(lesson));
    return {
      user_key: userKey,
      track: trackResponse,
      course: courseResponse,
      progress: getCourseProgress(course.id),
      lessons,
      first_lesson_slug: course.lessons[0]?.slug || null,
      next_lesson_slug: pickNextLessonSlug(course),
    };
  }

  function buildLessonResponse(userKey, courseSlug, lessonSlug) {
    const track = ACADEMY_TRACKS.find((item) => item.courses.some((course) => course.slug === courseSlug));
    if (!track) return null;
    const course = track.courses.find((item) => item.slug === courseSlug);
    if (!course) return null;
    const lesson = course.lessons.find((item) => item.slug === lessonSlug);
    if (!lesson) return null;
    const trackResponse = buildTrackResponse(track);
    const courseResponse = trackResponse.courses.find((item) => item.slug === courseSlug);
    const lessonIndex = course.lessons.findIndex((item) => item.slug === lessonSlug);
    return {
      user_key: userKey,
      track: trackResponse,
      course: courseResponse,
      course_progress: getCourseProgress(course.id),
      lesson: buildLessonSummary(lesson),
      lesson_progress: getLessonProgress(lesson.id),
      content_markdown: lesson.content_markdown,
      resources: lesson.resources.map(buildResource),
      lesson_navigation: course.lessons.map((item) => buildLessonSummary(item)),
      previous_lesson_slug: lessonIndex > 0 ? course.lessons[lessonIndex - 1].slug : null,
      next_lesson_slug: lessonIndex >= 0 && lessonIndex + 1 < course.lessons.length ? course.lessons[lessonIndex + 1].slug : null,
    };
  }

  function deriveCourseState(course) {
    const completed = course.lessons.filter((lesson) => isLessonComplete(getLessonProgress(lesson.id))).length;
    const started = course.lessons.some((lesson) => isLessonStarted(getLessonProgress(lesson.id)));
    if (completed === course.lessons.length && course.lessons.length > 0) {
      return { status: "completed", completion_percent: 100 };
    }
    if (started) {
      return { status: "in_progress", completion_percent: Math.round((completed / course.lessons.length) * 10000) / 100 };
    }
    return { status: "not_started", completion_percent: 0 };
  }

  function updateLessonProgress(lessonId, payload) {
    const lesson = state.index.lessonsById.get(lessonId);
    if (!lesson) {
      return null;
    }
    const progress = state.lessonProgressById.get(lessonId) || lessonProgress();
    const rawPercent = Number(payload?.completion_percent ?? progress.completion_percent ?? 0);
    let status = typeof payload?.status === "string" ? payload.status : null;
    let completion = Number.isFinite(rawPercent) ? rawPercent : 0;
    if (!status) {
      status = completion >= 100 ? "completed" : completion > 0 ? "in_progress" : "not_started";
    }
    if (status === "completed") {
      completion = 100;
    } else if (status === "not_started" && completion > 0) {
      status = "in_progress";
    }
    progress.status = status;
    progress.completion_percent = Math.min(100, Math.max(0, Math.round(completion * 100) / 100));
    if (status !== "not_started" && !progress.started_at) {
      progress.started_at = new Date().toISOString();
    }
    if (status === "completed") {
      progress.completed_at = new Date().toISOString();
    } else if (status !== "completed") {
      progress.completed_at = null;
    }
    state.lessonProgressById.set(lessonId, progress);

    const course = state.index.coursesById.get(lesson.course_id);
    if (course) {
      const derived = deriveCourseState(course);
      const courseProgressRow = state.courseProgressById.get(course.id) || courseProgress({ course_id: course.id });
      courseProgressRow.status = derived.status;
      courseProgressRow.completion_percent = derived.completion_percent;
      courseProgressRow.last_lesson_id = lesson.id;
      if (derived.status !== "not_started" && !courseProgressRow.started_at) {
        courseProgressRow.started_at = new Date().toISOString();
      }
      if (derived.status === "completed") {
        courseProgressRow.completed_at = new Date().toISOString();
      } else if (derived.status !== "completed") {
        courseProgressRow.completed_at = null;
      }
      state.courseProgressById.set(course.id, courseProgressRow);
    }

    return {
      lesson_progress: getLessonProgress(lessonId),
      course_progress: course ? getCourseProgress(lesson.course_id) : null,
    };
  }

  function updateCourseProgress(courseId, payload) {
    const course = state.index.coursesById.get(courseId);
    if (!course) {
      return null;
    }
    const progress = state.courseProgressById.get(courseId) || courseProgress({ course_id: courseId });
    let status = typeof payload?.status === "string" ? payload.status : progress.status;
    let completion = Number(payload?.completion_percent ?? progress.completion_percent ?? 0);
    if (status === "completed") {
      completion = 100;
    } else if (status === "not_started" && completion > 0) {
      status = "in_progress";
    } else if (!status) {
      status = completion >= 100 ? "completed" : completion > 0 ? "in_progress" : "not_started";
    }
    progress.status = status;
    progress.completion_percent = Math.min(100, Math.max(0, Math.round(completion * 100) / 100));
    progress.last_lesson_id = payload?.last_lesson_id || progress.last_lesson_id || course.lessons[0]?.id || null;
    if (status !== "not_started" && !progress.started_at) {
      progress.started_at = new Date().toISOString();
    }
    if (status === "completed") {
      progress.completed_at = new Date().toISOString();
    } else if (status !== "completed") {
      progress.completed_at = null;
    }
    state.courseProgressById.set(courseId, progress);
    return getCourseProgress(courseId);
  }

  return {
    reset,
    buildTracksResponse,
    buildDashboardResponse,
    buildCourseResponse,
    buildLessonResponse,
    updateLessonProgress,
    updateCourseProgress,
  };
}

export const academyStore = createAcademyStore();
export { ACADEMY_TRACKS, createAcademyStore };
