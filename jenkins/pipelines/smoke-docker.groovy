// Smoke pipeline, Docker version -> job "eventhub-bdd-smoke-docker".
// Same tests as smoke.groovy, but inside the eventhub-bdd-tests container (see Dockerfile), so the
// agent only needs Docker: no Python, Chrome or pip on the machine itself.
//
// Builds may run at the same time: each one uses its own workspace, its own Compose project
// and its own CPU/memory share (TEST_CPUS / TEST_MEMORY), so runs can't step on each other.
//
// No trigger here on purpose, so a commit doesn't run smoke twice (smoke.groovy already polls Git).
// To switch to Docker for good, move the pollSCM trigger here and delete smoke.groovy.

// Branch to test. To run another branch once: open a build -> Replay -> change this value -> Run.
def BRANCH = 'develop'

pipeline {
    agent any

    options {
        skipDefaultCheckout() // the Checkout stage below does it, using BRANCH
        timestamps()
        timeout(time: 30, unit: 'MINUTES')
        buildDiscarder(logRotator(numToKeepStr: '30', artifactNumToKeepStr: '10'))
    }

    environment {
        PATH = "/usr/local/bin:/opt/homebrew/bin:/Applications/Docker.app/Contents/Resources/bin:${env.PATH}"
        // Unique per build: concurrent builds get separate containers and networks.
        COMPOSE_PROJECT_NAME = "${env.JOB_NAME}-${env.BUILD_NUMBER}"
        BROWSER = 'chrome'
        MARKERS = 'smoke'
        WORKERS = '2'
        RERUNS = '1'
        TEST_CPUS = '2'
        TEST_MEMORY = '3g'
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

        stage('Smoke Tests') {
            steps {
                // Jenkins credential (Username with password), ID 'eventhub-test-user'.
                // `-e NAME` (no value) copies the variable from this shell into the container.
                withCredentials([usernamePassword(credentialsId: 'eventhub-test-user',
                                                  usernameVariable: 'EVENTHUB_USERNAME',
                                                  passwordVariable: 'EVENTHUB_PASSWORD')]) {
                    sh '''
                        docker compose run --rm \
                            -e EVENTHUB_USERNAME -e EVENTHUB_PASSWORD \
                            tests --browser "$BROWSER" -m "$MARKERS" \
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
            echo 'Smoke tests (Docker) failed. Check Test Results, report.html and screenshots.'
        }
    }
}
