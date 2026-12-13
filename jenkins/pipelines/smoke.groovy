// Smoke pipeline: runs on a schedule, every weekday morning (cron only, no Git polling).
// Quick health check: @smoke scenarios, headless Chrome, in parallel.
// Picked up automatically by the seed job -> job "eventhub-bdd-smoke".

// Branch to test. To run another branch once: open a build -> Replay -> change this value -> Run.
def BRANCH = 'develop'

pipeline {
    agent any

    triggers {
        // TZ pins the schedule to IST whatever the machine's clock is set to.
        cron('''TZ=Asia/Kolkata
H 9 * * 1-5''') // ~09:00 Mon–Fri IST; H spreads the exact minute to avoid load spikes
    }

    options {
        skipDefaultCheckout() // the Checkout stage below does it, using BRANCH
        timestamps()
        timeout(time: 30, unit: 'MINUTES')
        buildDiscarder(logRotator(numToKeepStr: '30', artifactNumToKeepStr: '10'))
        disableConcurrentBuilds(abortPrevious: true)
    }

    environment {
        PATH = "/Library/Frameworks/Python.framework/Versions/3.13/bin:/usr/local/bin:/opt/homebrew/bin:${env.PATH}"
        CI = 'true'
        HEADLESS = 'true'
        BROWSER = 'chrome'
        MARKERS = 'smoke'
        WORKERS = '2'
        RERUNS = '1'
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

        stage('Install') {
            steps {
                sh '''
                    python3 --version
                    python3 -m venv .venv
                    . .venv/bin/activate
                    pip install -q --upgrade pip
                    pip install -q -r requirements.txt
                    rm -rf reports logs
                '''
            }
        }

        stage('Smoke Tests') {
            steps {
                // Jenkins credential (Username with password), ID 'eventhub-test-user'.
                withCredentials([usernamePassword(credentialsId: 'eventhub-test-user',
                                                  usernameVariable: 'EVENTHUB_USERNAME',
                                                  passwordVariable: 'EVENTHUB_PASSWORD')]) {
                    sh '''
                        . .venv/bin/activate
                        pytest --headless --browser "$BROWSER" -m "$MARKERS" \
                               -n "$WORKERS" --reruns "$RERUNS" --reruns-delay 2 \
                               --junitxml=reports/junit.xml
                    '''
                }
            }
        }
    }

    post {
        always {
            junit testResults: 'reports/junit.xml', allowEmptyResults: true
            // Allure Jenkins plugin: adds an "Allure Report" link to the build page.
            allure results: [[path: 'reports/allure-results']]
            archiveArtifacts artifacts: 'reports/report.html, reports/junit.xml', allowEmptyArchive: true
            archiveArtifacts artifacts: 'reports/screenshots/**, logs/**', allowEmptyArchive: true
        }
        failure {
            echo 'Smoke tests failed. Check Test Results, the Allure Report, report.html and screenshots.'
        }
    }
}
