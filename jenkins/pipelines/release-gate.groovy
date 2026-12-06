// Release gate (CD) -> job "eventhub-bdd-release-gate".
//
// Promotes one version of the app through QA -> Staging -> Production, with the test suite as the
// quality gate at every step:
//
//   Deploy QA -> Regression on QA -> [approval] -> Deploy Staging -> Smoke on Staging
//             -> [approval] -> Deploy Production -> Smoke on Production (rollback if it fails)
//
// A version only moves on if the tests on the previous environment passed and someone approved it.
//
// Who starts it: the app's own build pipeline, once it has built a new version, e.g.
//     build job: 'eventhub-bdd-release-gate', wait: false,
//           parameters: [string(name: 'APP_VERSION', value: '1.4.0')]
// or a person via "Build with Parameters".
//
// Deploying: this repo only holds tests, so the actual deploy is delegated to the app's deploy job
// (DEPLOY_JOB), called with APP_VERSION and TARGET_ENV. Leave DEPLOY_JOB empty to run the gate
// against whatever is already deployed (that is how it runs against the public EventHub site).
//
// Tests run in the Docker image (see Dockerfile). For a real release pin TEST_IMAGE to a published
// version (built by .github/workflows/release.yml), so every environment is tested with the same
// image; empty = build the image from this checkout.

// Branch the docker-compose.yml (and, without TEST_IMAGE, the tests) come from.
def BRANCH = 'develop'

// Jenkins credential per environment (Username with password). Real environments usually have
// separate test accounts; all three point to the same one here.
def CREDENTIALS = [qa: 'eventhub-test-user', staging: 'eventhub-test-user', production: 'eventhub-test-user']

// Calls the app's deploy job, if one is configured.
def deploy(String targetEnv, String version) {
    if (!params.DEPLOY_JOB?.trim()) {
        echo "DEPLOY_JOB is empty: not deploying, testing ${targetEnv} as it is."
        return
    }
    echo "Deploying ${version} to ${targetEnv} via ${params.DEPLOY_JOB}"
    build job: params.DEPLOY_JOB.trim(), wait: true, propagate: true, parameters: [
        string(name: 'APP_VERSION', value: version),
        string(name: 'TARGET_ENV', value: targetEnv),
    ]
}

// Runs the suite in a container against one environment and publishes the results.
def runTests(String targetEnv, String url, String markers, Map credentials, String branch) {
    deleteDir()
    checkout([$class: 'GitSCM', branches: [[name: "*/${branch}"]], userRemoteConfigs: scm.userRemoteConfigs])

    withEnv([
        "BASE_URL=${url}",
        "MARKERS=${markers}",
        "TARGET_ENV=${targetEnv}",
        "COMPOSE_PROJECT_NAME=${env.JOB_NAME}-${env.BUILD_NUMBER}-${targetEnv}",
    ]) {
        try {
            sh '''
                rm -rf reports logs && mkdir -p reports logs
                if [ -n "$TEST_IMAGE" ]; then
                    docker pull "$TEST_IMAGE"       # docker-compose.yml uses TEST_IMAGE when it is set
                else
                    docker compose build tests
                fi
            '''
            withCredentials([usernamePassword(credentialsId: credentials[targetEnv],
                                              usernameVariable: 'EVENTHUB_USERNAME',
                                              passwordVariable: 'EVENTHUB_PASSWORD')]) {
                sh '''
                    echo "Testing $TARGET_ENV at $BASE_URL (markers: ${MARKERS:-all})"
                    docker compose run --rm \
                        -e EVENTHUB_USERNAME -e EVENTHUB_PASSWORD -e BASE_URL \
                        tests --browser "$BROWSER" ${MARKERS:+-m "$MARKERS"} \
                              -n "$WORKERS" --reruns 1 --reruns-delay 2 \
                              --junitxml=reports/junit.xml
                '''
            }
        } finally {
            sh '''
                docker compose down --remove-orphans || true
                mkdir -p "results/$TARGET_ENV" && cp -R reports logs "results/$TARGET_ENV/" 2>/dev/null || true
            '''
            junit testResults: "results/${targetEnv}/reports/junit.xml", allowEmptyResults: true
            archiveArtifacts artifacts: "results/${targetEnv}/**", allowEmptyArchive: true
        }
    }
}

// Waits for a person to approve the next promotion. Runs without an agent, so it holds no executor.
def approve(String targetEnv) {
    timeout(time: 1, unit: 'DAYS') {
        input message: "Promote ${params.APP_VERSION} to ${targetEnv}?",
              ok: "Deploy to ${targetEnv}",
              submitter: params.APPROVERS?.trim() ?: null
    }
}

pipeline {
    agent none // each stage takes an agent only while it works; approvals wait without one

    parameters {
        string(name: 'APP_VERSION', defaultValue: '', description: 'Version of the app to deliver (required), e.g. 1.4.0')
        string(name: 'TEST_IMAGE', defaultValue: '', description: 'Test image to use, e.g. ghcr.io/archyneha/eventhub-bdd-tests:1.2.0 (empty = build from this checkout)')
        string(name: 'DEPLOY_JOB', defaultValue: '', description: 'Jenkins job that deploys the app (gets APP_VERSION and TARGET_ENV). Empty = do not deploy')
        string(name: 'ROLLBACK_VERSION', defaultValue: '', description: 'Version to redeploy to production if production smoke fails (needs DEPLOY_JOB)')
        string(name: 'QA_URL', defaultValue: 'https://eventhub.rahulshettyacademy.com', description: 'QA environment')
        string(name: 'STAGING_URL', defaultValue: 'https://eventhub.rahulshettyacademy.com', description: 'Staging environment')
        string(name: 'PROD_URL', defaultValue: 'https://eventhub.rahulshettyacademy.com', description: 'Production environment')
        string(name: 'APPROVERS', defaultValue: '', description: 'Comma-separated Jenkins users/groups allowed to approve promotions (empty = anyone)')
        choice(name: 'BROWSER', choices: ['chrome', 'firefox'], description: 'Browser to test with')
    }

    options {
        timestamps()
        disableConcurrentBuilds() // one release in flight at a time; the next one queues
        buildDiscarder(logRotator(numToKeepStr: '50', artifactNumToKeepStr: '20'))
    }

    environment {
        PATH = "/usr/local/bin:/opt/homebrew/bin:/Applications/Docker.app/Contents/Resources/bin:${env.PATH}"
        TEST_IMAGE = "${params.TEST_IMAGE ?: ''}"
        BROWSER = "${params.BROWSER ?: 'chrome'}"
        WORKERS = '3'
        TEST_CPUS = '2'
        TEST_MEMORY = '3g'
    }

    stages {
        // `params` is empty on the job's very first build (the seed job triggers one to register it):
        // skip everything then, instead of starting a release with no version.
        stage('Release') {
            when {
                beforeAgent true
                expression { params.APP_VERSION != null }
            }
            stages {
                stage('Validate') {
                    steps {
                        script {
                            if (!params.APP_VERSION?.trim()) {
                                error 'APP_VERSION is required.'
                            }
                            currentBuild.displayName = "#${env.BUILD_NUMBER} ${params.APP_VERSION}"
                        }
                    }
                }

                stage('QA: deploy + regression') {
                    agent any
                    options { timeout(time: 90, unit: 'MINUTES') }
                    steps {
                        script {
                            deploy('qa', params.APP_VERSION)
                            runTests('qa', params.QA_URL, '', CREDENTIALS, BRANCH) // whole suite
                        }
                    }
                }

                stage('Approve Staging') {
                    steps { script { approve('staging') } }
                }

                stage('Staging: deploy + smoke') {
                    agent any
                    options { timeout(time: 30, unit: 'MINUTES') }
                    steps {
                        script {
                            deploy('staging', params.APP_VERSION)
                            runTests('staging', params.STAGING_URL, 'smoke', CREDENTIALS, BRANCH)
                        }
                    }
                }

                stage('Approve Production') {
                    steps { script { approve('production') } }
                }

                stage('Production: deploy + smoke') {
                    agent any
                    options { timeout(time: 30, unit: 'MINUTES') }
                    steps {
                        script {
                            deploy('production', params.APP_VERSION)
                            // Smoke scenarios only read pages (no bookings), so they are safe on production.
                            runTests('production', params.PROD_URL, 'smoke', CREDENTIALS, BRANCH)
                        }
                    }
                    post {
                        failure {
                            script {
                                if (params.DEPLOY_JOB?.trim() && params.ROLLBACK_VERSION?.trim()) {
                                    echo "Production check failed: rolling back to ${params.ROLLBACK_VERSION}"
                                    deploy('production', params.ROLLBACK_VERSION)
                                } else {
                                    echo 'Production check failed. No automatic rollback (needs DEPLOY_JOB and ROLLBACK_VERSION).'
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    post {
        success {
            script {
                if (params.APP_VERSION?.trim()) {
                    currentBuild.description = "${params.APP_VERSION} released to production"
                }
            }
        }
        aborted {
            echo 'Release stopped (approval rejected or timed out, or the build was aborted).'
        }
    }
}
