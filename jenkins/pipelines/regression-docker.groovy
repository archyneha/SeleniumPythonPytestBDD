// Regression pipeline, Docker version -> job "eventhub-bdd-regression-docker".
// Same tests and parameters as regression.groovy, but inside the eventhub-bdd-tests container
// (see Dockerfile), so the agent only needs Docker.
//
// Builds may run at the same time (e.g. one per browser): each one uses its own workspace, its own
// Compose project and its own CPU/memory share, so runs can't step on each other.
//
// No cron here on purpose, so the nightly suite doesn't run twice (regression.groovy has the cron).
// To switch to Docker for good, move the cron trigger here and delete regression.groovy.

// Branch to test. To run another branch once: open a build -> Replay -> change this value -> Run.
def BRANCH = 'develop'

pipeline {
    agent any

    parameters {
        choice(name: 'BROWSER', choices: ['chrome', 'firefox'], description: 'Browser to run on (Edge is not in the image)')
        string(name: 'MARKERS', defaultValue: '', description: 'pytest marker expression, e.g. "smoke" or "login and not negative" (empty = all)')
        string(name: 'WORKERS', defaultValue: '3', description: 'Parallel workers inside the container (pytest-xdist -n)')
        string(name: 'RERUNS', defaultValue: '1', description: 'Retries per failed scenario')
        string(name: 'BASE_URL', defaultValue: 'https://eventhub.rahulshettyacademy.com', description: 'App under test')
        string(name: 'TEST_CPUS', defaultValue: '2', description: 'CPU limit for this run\'s container')
        string(name: 'TEST_MEMORY', defaultValue: '3g', description: 'Memory limit for this run\'s container')
    }

    options {
        skipDefaultCheckout() // the Checkout stage below does it, using BRANCH
        timestamps()
        timeout(time: 60, unit: 'MINUTES')
        buildDiscarder(logRotator(numToKeepStr: '30', artifactNumToKeepStr: '10'))
    }

    environment {
        PATH = "/usr/local/bin:/opt/homebrew/bin:/Applications/Docker.app/Contents/Resources/bin:${env.PATH}"
        // Unique per build: concurrent builds get separate containers and networks.
        COMPOSE_PROJECT_NAME = "${env.JOB_NAME}-${env.BUILD_NUMBER}"
        // `params` is empty on a job's very first build (the seed job triggers one), so fall back to defaults.
        BROWSER = "${params.BROWSER ?: 'chrome'}"
        MARKERS = "${params.MARKERS ?: ''}"
        WORKERS = "${params.WORKERS ?: '3'}"
        RERUNS = "${params.RERUNS ?: '1'}"
        BASE_URL = "${params.BASE_URL ?: 'https://eventhub.rahulshettyacademy.com'}"
        TEST_CPUS = "${params.TEST_CPUS ?: '2'}"
        TEST_MEMORY = "${params.TEST_MEMORY ?: '3g'}"
    }

    stages {
        stage('Checkout') {
            steps {
                // Same repo and credentials as the job; only the branch comes from BRANCH above.
                checkout([$class: 'GitSCM',
                          branches: [[name: "*/${BRANCH}"]],
                          userRemoteConfigs: scm.userRemoteConfigs])
                echo "Testing branch: ${BRANCH}"
            }
        }

        stage('Build image') {
            steps {
                sh '''
                    docker version --format 'Docker {{.Server.Version}}'
                    rm -rf reports logs && mkdir -p reports logs
                    docker compose build tests
                '''
            }
        }

        stage('Regression Tests') {
            steps {
                withCredentials([usernamePassword(credentialsId: 'eventhub-test-user',
                                                  usernameVariable: 'EVENTHUB_USERNAME',
                                                  passwordVariable: 'EVENTHUB_PASSWORD')]) {
                    sh '''
                        docker compose run --rm \
                            -e EVENTHUB_USERNAME -e EVENTHUB_PASSWORD -e BASE_URL \
                            tests --browser "$BROWSER" ${MARKERS:+-m "$MARKERS"} \
                                  -n "$WORKERS" --reruns "$RERUNS" --reruns-delay 2 \
                                  --junitxml=reports/junit.xml
                    '''
                }
            }
        }
    }

    post {
        always {
            sh 'docker compose down --remove-orphans || true'
            junit testResults: 'reports/junit.xml', allowEmptyResults: true
            archiveArtifacts artifacts: 'reports/report.html, reports/junit.xml', allowEmptyArchive: true
            archiveArtifacts artifacts: 'reports/screenshots/**, logs/**', allowEmptyArchive: true
        }
        failure {
            echo "Regression (Docker) failed on ${env.BROWSER}. Check Test Results, report.html and screenshots."
        }
    }
}
